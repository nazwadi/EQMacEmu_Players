"""
The published SHA-256 of each message's text: the canonical form it is taken over (patch/text_hash.py), keeping it
in step on save, the .txt address that serves exactly the bytes hashed, the exports, the message page's note, the
check command and migration 0090.
"""
import datetime
import hashlib
import importlib
import io
import json
import shutil
import subprocess
import unittest
from types import SimpleNamespace
from unittest import mock

from django.contrib import admin
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import models
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import resolve, reverse

from patch import views
from patch.admin import PatchMessageAdmin
from patch.models import PatchMessage, refresh_text_sha256
from patch.text_hash import CANONICAL_RULE, canonical_bytes, canonical_text, message_sha256

UTC = datetime.timezone.utc
SITE = 'https://archive.example.org'
fill_migration = importlib.import_module('patch.migrations.0090_message_text_sha256')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class CanonicalFormTests(SimpleTestCase):
    def test_header_one_line_feed_then_the_text(self):
        self.assertEqual(canonical_text('Header', 'Line one\nLine two'), 'Header\nLine one\nLine two')

    def test_no_header_is_the_text_alone(self):
        self.assertEqual(canonical_text('', 'Text'), 'Text')
        self.assertEqual(canonical_text(None, 'Text'), 'Text')

    def test_no_text(self):
        self.assertEqual(canonical_text('Header', None), 'Header\n')
        self.assertEqual(canonical_text('', None), '')
        self.assertEqual(message_sha256('', ''), sha(b''))  # e3b0c442...

    def test_crlf_becomes_lf(self):
        self.assertEqual(canonical_text('H', 'a\r\nb\r\n'), 'H\na\nb\n')

    def test_a_lone_cr_becomes_lf(self):
        self.assertEqual(canonical_text('H', 'a\rb\r\r\nc'), 'H\na\nb\n\nc')

    def test_line_endings_in_the_header_too(self):
        self.assertEqual(canonical_text('H1\r\nH2', 'b'), 'H1\nH2\nb')

    def test_crlf_and_lf_versions_of_a_text_have_one_checksum(self):
        self.assertEqual(message_sha256('H', 'a\r\nb\r\n'), message_sha256('H', 'a\nb\n'))

    def test_trailing_spaces_and_tabs_are_removed_from_each_line(self):
        self.assertEqual(canonical_text('Header \t', 'a  \nb\t\n\t \nc  '), 'Header\na\nb\n\nc')
        self.assertEqual(canonical_text('H', 'a \r\nb\t\r\n'), 'H\na\nb\n')

    def test_leading_space_and_other_whitespace_are_kept(self):
        # Only spaces and tabs at line ends go: indentation, form feeds, no-break spaces and Unicode line
        # separators stay, and no final line feed is added or removed
        self.assertEqual(canonical_text('', '  indented\n'), '  indented\n')
        self.assertEqual(canonical_text('', 'a\x0c\nb \nc d'), 'a\x0c\nb \nc d')
        self.assertEqual(canonical_text('', 'a\n\n\n'), 'a\n\n\n')
        self.assertEqual(canonical_text('', 'no final line feed'), 'no final line feed')

    def test_unicode_normalization_form_c(self):
        decomposed = 'Café and 가'  # e + combining acute; Hangul jamo
        self.assertEqual(canonical_text('', decomposed), 'Café and 가')
        self.assertEqual(message_sha256('', decomposed), message_sha256('', 'Café and 가'))

    def test_non_ascii_is_utf8_without_a_byte_order_mark(self):
        data = canonical_bytes('パッチ', '“quoted” — café')
        self.assertEqual(data, 'パッチ\n“quoted” — café'.encode('utf-8'))
        self.assertFalse(data.startswith(b'\xef\xbb\xbf'))

    def test_the_checksum_is_sha256_of_those_bytes_in_lower_case_hex(self):
        self.assertEqual(message_sha256('', 'abc'),
                         'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
        checksum = message_sha256('April 28th, 1999', 'Fixed a bug.\r\n')
        self.assertEqual(checksum, sha(b'April 28th, 1999\nFixed a bug.\n'))
        self.assertRegex(checksum, r'^[0-9a-f]{64}$')

    @unittest.skipUnless(shutil.which('sha256sum'), 'needs sha256sum')
    def test_sha256sum_of_the_bytes_gives_the_checksum(self):
        for header, body in [('Header', 'a \r\nb\r\n“c”'), ('', 'Café\rline')]:
            out = subprocess.run(['sha256sum'], input=canonical_bytes(header, body), capture_output=True, check=True)
            self.assertEqual(out.stdout.decode().split()[0], message_sha256(header, body))

    def test_the_rule_as_published_names_every_step(self):
        for words in ('line feed', 'CR LF', 'lone CR', 'spaces and tabs at the end of each line',
                      'Normalization Form C', 'UTF-8', 'never altered'):
            self.assertIn(words, CANONICAL_RULE)


class SaveKeepsTheChecksumTests(SimpleTestCase):
    NOW = datetime.datetime(2027, 1, 5, 12, tzinfo=UTC)

    def saved(self, header='Header', body='Line one'):
        message = PatchMessage(pk=3, header=header, body_plaintext=body, slug='2001-03-01-1',
                               patch_date=datetime.datetime(2001, 3, 1, tzinfo=UTC),
                               text_sha256=message_sha256(header, body))
        message._state.adding = False
        message._saved_raw = {'header': header, 'body_plaintext': body}
        return message

    def save(self, message, **kwargs):
        with mock.patch.object(models.Model, 'save') as saved, \
                mock.patch('patch.models.timezone.now', return_value=self.NOW):
            message.save(**kwargs)
        return saved.call_args

    def test_a_new_message_gets_its_checksum(self):
        message = PatchMessage(header='H', body_plaintext='Text', patch_date=datetime.datetime(2001, 3, 1, tzinfo=UTC))
        self.save(message)
        self.assertEqual(message.text_sha256, message_sha256('H', 'Text'))
        self.assertIsNone(message.text_corrected_at)

    def test_a_correction_changes_the_checksum_and_is_dated(self):
        message = self.saved()
        message.body_plaintext = 'Line 1'
        self.save(message)
        self.assertEqual(message.text_sha256, message_sha256('Header', 'Line 1'))
        self.assertEqual(message.text_corrected_at, self.NOW)

    def test_other_changes_leave_it(self):
        message = self.saved()
        before = message.text_sha256
        message.expansion = 'kunark'
        call = self.save(message, update_fields=['expansion'])
        self.assertEqual(message.text_sha256, before)
        self.assertEqual(set(call.kwargs['update_fields']), {'expansion'})

    def test_saving_one_text_field_hashes_it_with_the_stored_other(self):
        message = self.saved(body='Stored body')
        message.header = 'New header'
        message.body_plaintext = 'Changed in memory, not saved'
        call = self.save(message, update_fields=['header'])
        self.assertEqual(message.text_sha256, message_sha256('New header', 'Stored body'))
        self.assertIn('text_sha256', call.kwargs['update_fields'])

    def test_a_line_ending_change_keeps_the_checksum_and_is_no_correction(self):
        message = self.saved(body='a\nb')
        message.body_plaintext = 'a\r\nb'  # as a browser sends the admin's text box back
        call = self.save(message, update_fields=['body_plaintext'])
        self.assertEqual(message.text_sha256, message_sha256('Header', 'a\nb'))
        self.assertIsNone(message.text_corrected_at)
        self.assertEqual(set(call.kwargs['update_fields']), {'body_plaintext'})

    def test_the_canonical_text_and_its_address(self):
        message = self.saved(body='x \r\n')
        self.assertEqual(message.canonical_text, 'Header\nx\n')
        self.assertEqual(message.text_url, '/patch/view/2001-03-01-1.txt')


class RefreshForMigrationsTests(SimpleTestCase):
    def test_sets_the_checksums_that_differ(self):
        model = mock.MagicMock()
        model._meta.concrete_fields = [SimpleNamespace(name='text_sha256')]
        messages = mock.MagicMock(model=model)
        messages.values_list.return_value = [(1, 'H', 'a', message_sha256('H', 'a')), (2, 'H', 'b', '')]
        self.assertEqual(refresh_text_sha256(messages), 1)
        model._base_manager.filter.assert_called_once_with(pk=2)
        model._base_manager.filter.return_value.update.assert_called_once_with(text_sha256=message_sha256('H', 'b'))

    def test_a_model_from_before_the_checksum_has_nothing_to_set(self):
        model = mock.MagicMock()
        model._meta.concrete_fields = [SimpleNamespace(name='header')]
        messages = mock.MagicMock(model=model)
        self.assertEqual(refresh_text_sha256(messages), 0)
        messages.values_list.assert_not_called()


def request(path='/'):
    from django.contrib.auth.models import AnonymousUser
    req = RequestFactory().get(path)
    req.user = AnonymousUser()
    return req


@override_settings(SITE_URL=SITE + '/')
class TextAddressTests(SimpleTestCase):
    def test_the_address(self):
        self.assertEqual(reverse('patch:text', kwargs={'slug': '1999-04-28-1'}), '/patch/view/1999-04-28-1.txt')
        self.assertEqual(resolve('/patch/view/1999-04-28-1.txt').func, views.patch_text)
        self.assertEqual(resolve('/patch/view/1999-04-28-1').func, views.view_patch_message)

    def test_serves_exactly_the_bytes_hashed(self):
        message = PatchMessage(slug='1999-04-28-1', header='Header', body_plaintext='Café \r\nline\r\n',
                               patch_date=datetime.datetime(1999, 4, 28, tzinfo=UTC))
        with mock.patch.object(views, 'PatchMessage') as patches:
            patches.objects.filter.return_value.first.return_value = message
            response = views.patch_text(request('/patch/view/1999-04-28-1.txt'), '1999-04-28-1')
        self.assertEqual(response.content, 'Header\nCafé\nline\n'.encode('utf-8'))
        self.assertEqual(sha(response.content), message_sha256(message.header, message.body_plaintext))
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(response['Link'], f'<{SITE}/patch/view/1999-04-28-1>; rel="canonical"')
        self.assertEqual(response['X-Robots-Tag'], 'noindex')

    def test_an_earlier_address_redirects(self):
        with mock.patch.object(views, 'PatchMessage') as patches, \
                mock.patch.object(views, 'moved_patch', return_value='moved') as moved:
            patches.objects.filter.return_value.first.return_value = None
            self.assertEqual(views.patch_text(request('/patch/view/old.txt'), 'old'), 'moved')
        moved.assert_called_once_with('old', 'patch:text')


@override_settings(SITE_URL=SITE + '/')
class ExportTests(SimpleTestCase):
    def test_json_has_the_checksum_and_the_address_of_its_bytes(self):
        pm = PatchMessage(slug='2001-01-14-1', title='T', header='H', body_plaintext='Text', patch_type='news',
                          patch_date=datetime.datetime(2001, 1, 14, tzinfo=UTC), patch_year=2001,
                          text_sha256=message_sha256('H', 'Text'))
        pm.credited_source, pm.other_sources = None, []
        rows = mock.MagicMock()
        rows.__iter__.return_value = iter([pm])
        rows.aggregate.return_value = {'first': 2001, 'last': 2001}
        with mock.patch.object(views, 'exported_messages', return_value=(rows, 'everquest-patches')), \
                mock.patch.object(PatchMessage, 'tags'), mock.patch.object(PatchMessage, 'date_claims'):
            body = b''.join(views.export_json(request('/patch/export/json/')).streaming_content).decode()
        record = json.loads(body)[0]
        self.assertEqual(record['text_sha256'], message_sha256('H', 'Text'))
        self.assertEqual(record['text_url'], f'{SITE}/patch/view/2001-01-14-1.txt')


class MessagePageNoteTests(SimpleTestCase):
    def render(self, **extra):
        message = SimpleNamespace(text_sha256='ab' * 32, text_corrected_at=None, **extra)
        return render_to_string('patch/includes/text_checksum.html', {
            'patch_message': message, 'checksum_rule': CANONICAL_RULE,
            'text_url': f'{SITE}/patch/view/1999-04-28-1.txt'})

    def test_the_checksum_copyable_and_the_command_that_reproduces_it(self):
        html = self.render()
        self.assertIn('ab' * 32, html)
        self.assertIn('data-copy-target="text-sha256"', html)
        self.assertIn(f'curl -sfS {SITE}/patch/view/1999-04-28-1.txt | sha256sum', html)
        self.assertIn('<summary>How to verify</summary>', html)

    def test_a_correction_date_is_shown_with_it(self):
        self.assertNotIn('last\n            corrected', self.render())
        message = SimpleNamespace(text_sha256='ab' * 32, text_corrected_at=datetime.datetime(2027, 1, 2, 12, tzinfo=UTC))
        html = render_to_string('patch/includes/text_checksum.html', {
            'patch_message': message, 'checksum_rule': CANONICAL_RULE, 'text_url': 'x'})
        self.assertIn('January 2, 2027', html)

    def test_nothing_without_a_checksum(self):
        html = render_to_string('patch/includes/text_checksum.html', {
            'patch_message': SimpleNamespace(text_sha256=''), 'checksum_rule': '', 'text_url': ''})
        self.assertEqual(html.strip(), '')


class AdminTests(SimpleTestCase):
    def test_the_text_is_saved_as_typed_and_the_checksum_is_read_only(self):
        model_admin = PatchMessageAdmin(PatchMessage, admin.site)
        req = RequestFactory().get('/')
        req.user = SimpleNamespace(is_active=True, is_staff=True, has_perm=lambda *a: True)
        form = model_admin.get_form(req)
        self.assertFalse(form.base_fields['body_plaintext'].strip)
        self.assertFalse(form.base_fields['header'].strip)
        self.assertIn('text_sha256', model_admin.readonly_fields)


class CheckCommandTests(SimpleTestCase):
    def run_command(self, rows, *args):
        out = io.StringIO()
        with mock.patch('patch.management.commands.check_message_hashes.PatchMessage') as patches:
            patches.objects.order_by.return_value.values_list.return_value.iterator.return_value = iter(rows)
            try:
                call_command('check_message_hashes', *args, stdout=out)
                error = None
            except CommandError as e:
                error = e
        return out.getvalue(), error, patches

    def test_all_matching(self):
        out, error, _ = self.run_command([(1, 'a', 'H', 'b', message_sha256('H', 'b'))])
        self.assertIsNone(error)
        self.assertIn('All 1 message checksums match', out)

    def test_a_mismatch_is_reported_and_fails(self):
        out, error, patches = self.run_command([(1, 'a', 'H', 'b', 'f' * 64), (2, 'c', 'H', 'd', '')])
        self.assertEqual(error.returncode, 1)
        self.assertIn('2 of 2', str(error))
        self.assertIn(f'a: stored {"f" * 64}, text gives {message_sha256("H", "b")}', out)
        patches.objects.filter.assert_not_called()  # read-only by default

    def test_update_stores_the_recomputed_checksums_only(self):
        out, error, patches = self.run_command([(7, 'a', 'H', 'b', '')], '--update')
        self.assertIsNone(error)
        patches.objects.filter.assert_called_once_with(pk=7)
        patches.objects.filter.return_value.update.assert_called_once_with(text_sha256=message_sha256('H', 'b'))


class MigrationTests(SimpleTestCase):
    def test_fills_every_message_from_its_text_and_undoes_by_dropping_the_column(self):
        historical = mock.MagicMock()
        historical.objects.values_list.return_value.iterator.return_value = iter([(1, 'H', 'a\r\n'), (2, '', None)])
        apps = mock.MagicMock()
        apps.get_model.return_value = historical
        fill_migration.fill(apps, None)
        historical.objects.filter.assert_any_call(pk=1)
        updates = [c.kwargs for c in historical.objects.filter.return_value.update.call_args_list]
        self.assertEqual(updates, [{'text_sha256': message_sha256('H', 'a\n')}, {'text_sha256': sha(b'')}])
        add, fill = fill_migration.Migration.operations
        self.assertEqual(add.name, 'text_sha256')
        self.assertTrue(fill.reversible)
