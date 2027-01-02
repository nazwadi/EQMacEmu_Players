"""
The two collections read from a message's type (patch history and context), the rules that keep them apart, the
times a message was added and corrected, and the migrations that add them and move messages between them.
"""
import datetime
import importlib
from types import SimpleNamespace
from unittest import mock

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import migrations as dj_migrations, models
from django.test import RequestFactory, SimpleTestCase

from patch import checks
from patch.admin import CollectionFilter, HISTORY_INLINES, KnownMissingMessageAdmin, PatchMessageAdmin
from patch.management.commands.import_patches import classify_patch_type
from patch.models import (CONTEXT, CONTEXT_TYPES, COLLECTION_RULE, PATCH_HISTORY, PATCH_HISTORY_TYPES,
                          PATCH_HISTORY_TYPES_SQL, PATCH_TYPE_CHOICES, KnownMissingMessage, PatchMessage,
                          collection_of, collection_sql, mark_text_corrected)

UTC = datetime.timezone.utc
timestamps = importlib.import_module('patch.migrations.0075_collections_and_timestamps')
reclassify = importlib.import_module('patch.migrations.0076_change_notices_hotfix_and_developer_posts')


class TypesTests(SimpleTestCase):
    def test_the_stored_types_and_the_two_new_ones(self):
        self.assertEqual(dict(PATCH_TYPE_CHOICES), {
            'patch': 'Patch', 'hotfix': 'Hotfix', 'change_notice': 'Change notice', 'press_release': 'Press Release',
            'news': 'News', 'developer_post': 'Developer post'})
        self.assertEqual(PatchMessage._meta.get_field('patch_type').choices, PATCH_TYPE_CHOICES)
        self.assertEqual(KnownMissingMessage._meta.get_field('patch_type').choices, PATCH_TYPE_CHOICES)

    def test_every_type_is_in_one_collection(self):
        self.assertEqual(PATCH_HISTORY_TYPES, ('patch', 'hotfix', 'change_notice'))
        self.assertEqual(CONTEXT_TYPES, ('developer_post', 'news', 'press_release'))
        self.assertEqual(set(PATCH_HISTORY_TYPES) | set(CONTEXT_TYPES), {t for t, _ in PATCH_TYPE_CHOICES})
        self.assertFalse(set(PATCH_HISTORY_TYPES) & set(CONTEXT_TYPES))
        for patch_type in PATCH_HISTORY_TYPES:
            self.assertEqual(collection_of(patch_type), PATCH_HISTORY)
        for patch_type in CONTEXT_TYPES:
            self.assertEqual(collection_of(patch_type), CONTEXT)

    def test_the_rule_is_in_the_help_text(self):
        self.assertIn(COLLECTION_RULE, PatchMessage._meta.get_field('patch_type').help_text)
        self.assertIn('goes live on a stated date', COLLECTION_RULE)
        self.assertIn('Promises or plans', COLLECTION_RULE)
        self.assertNotIn('\n', COLLECTION_RULE)  # one line

    def test_the_raw_sql_list(self):
        self.assertEqual(PATCH_HISTORY_TYPES_SQL, "'patch', 'hotfix', 'change_notice'")
        self.assertEqual(collection_sql(PATCH_HISTORY), " AND patch_type IN ('patch', 'hotfix', 'change_notice')")
        self.assertEqual(collection_sql(CONTEXT, 'm.patch_type'),
                         " AND m.patch_type IN ('developer_post', 'news', 'press_release')")
        self.assertEqual(collection_sql(None), '')


class QuerySetTests(SimpleTestCase):
    def types_filtered(self, qs):
        (lookup,) = qs.query.where.children
        self.assertEqual(lookup.lhs.target.name, 'patch_type')
        return tuple(lookup.rhs)

    def test_patch_history_and_context(self):
        self.assertEqual(self.types_filtered(PatchMessage.objects.patch_history()), PATCH_HISTORY_TYPES)
        self.assertEqual(self.types_filtered(PatchMessage.objects.context()), CONTEXT_TYPES)
        self.assertEqual(self.types_filtered(PatchMessage.objects.in_collection(CONTEXT)), CONTEXT_TYPES)
        self.assertFalse(PatchMessage.objects.in_collection(None).query.where)

    def test_the_message_knows_its_collection(self):
        notice = PatchMessage(patch_type='change_notice')
        self.assertEqual((notice.collection, notice.collection_label, notice.is_context),
                         (PATCH_HISTORY, 'Patch history', False))
        post = PatchMessage(patch_type='developer_post')
        self.assertEqual((post.collection, post.collection_label, post.is_context), (CONTEXT, 'Context', True))

    def test_a_missing_message_has_a_type_and_so_a_collection(self):
        self.assertEqual(KnownMissingMessage._meta.get_field('patch_type').default, 'patch')
        self.assertEqual(KnownMissingMessage(patch_type='developer_post').collection, CONTEXT)
        self.assertEqual(KnownMissingMessage().collection, PATCH_HISTORY)


class VersionRuleTests(SimpleTestCase):
    """A message and the one it is a version of are in the same collection."""

    def clean(self, message, other_versions=False):
        variants = mock.MagicMock()
        variants.exclude.return_value.exists.return_value = other_versions
        with mock.patch.object(models.Model, 'clean'), mock.patch.object(PatchMessage, 'variants', variants):
            message.clean()
        return variants

    def test_a_version_in_the_other_collection_is_refused(self):
        message = PatchMessage(patch_type='news', variant_of=PatchMessage(pk=5, patch_type='patch'))
        with self.assertRaises(ValidationError) as raised:
            self.clean(message)
        self.assertIn('variant_of', raised.exception.message_dict)
        self.assertIn('same collection', raised.exception.message_dict['variant_of'][0])

    def test_a_version_in_the_same_collection_is_fine(self):
        self.clean(PatchMessage(patch_type='change_notice', variant_of=PatchMessage(pk=5, patch_type='hotfix')))
        self.clean(PatchMessage(patch_type='news', variant_of=PatchMessage(pk=5, patch_type='developer_post')))

    def test_changing_the_type_of_a_message_with_versions_in_the_other_collection_is_refused(self):
        message = PatchMessage(pk=7, patch_type='news')
        with self.assertRaises(ValidationError) as raised:
            variants = self.clean(message, other_versions=True)
        self.assertIn('patch_type', raised.exception.message_dict)
        variants = self.clean(PatchMessage(pk=7, patch_type='news'), other_versions=False)
        variants.exclude.assert_called_once_with(patch_type__in=CONTEXT_TYPES)


class CollectionChecksTests(SimpleTestCase):
    def test_runs_only_when_the_database_is_asked_for(self):
        with mock.patch.object(checks, 'mismatched_versions') as versions:
            self.assertEqual(checks.check_collections(databases=None), [])
        versions.assert_not_called()

    def test_warns_of_versions_across_collections_and_context_with_history(self):
        with mock.patch.object(checks, 'mismatched_versions', return_value=[('2000-01-02-1', '2000-01-01-1')]), \
                mock.patch.object(checks, 'context_with_history', return_value=['2000-03-14-1']):
            found = checks.check_collections(databases=['default'])
        self.assertEqual([w.id for w in found], ['patch.W002', 'patch.W003'])
        self.assertIn('2000-01-02-1 is another version of 2000-01-01-1', found[0].msg)
        self.assertIn('2000-03-14-1 is context', found[1].msg)

    def test_mismatched_versions_reads_both_types(self):
        with mock.patch.object(PatchMessage, 'objects') as objects:
            objects.filter.return_value.values_list.return_value.order_by.return_value = [
                ('a', 'news', 'b', 'patch'), ('c', 'hotfix', 'd', 'change_notice'), ('e', 'news', 'f', 'press_release')]
            self.assertEqual(checks.mismatched_versions(), [('a', 'b')])


class HistoryLinksTests(SimpleTestCase):
    def test_the_patch_history_foreign_keys_offer_only_patch_history(self):
        from items.models import ItemPatchHistory
        from npcs.models import NPCPatchHistory
        from quests.models import QuestPatchHistory
        from spells.models import SpellPatchHistory
        from zones.models import ZonePatchHistory
        for model in (ItemPatchHistory, NPCPatchHistory, SpellPatchHistory, ZonePatchHistory, QuestPatchHistory):
            field = model._meta.get_field('patch')
            self.assertEqual(field.get_limit_choices_to(), {'patch_type__in': PATCH_HISTORY_TYPES}, model)

    def test_the_migrations_change_nothing_in_the_database(self):
        for app, name in [('items', '0007'), ('npcs', '0004'), ('spells', '0004'), ('zones', '0004'),
                          ('quests', '0012')]:
            migration = importlib.import_module(f'{app}.migrations.{name}_patch_history_only').Migration
            (operation,) = migration.operations
            self.assertIsInstance(operation, dj_migrations.AlterField)
            self.assertEqual(operation.name, 'patch')
            # limit_choices_to is a Django-only setting: no column, index or constraint changes with it
            self.assertIn('limit_choices_to', models.ForeignKey.non_db_attrs)
            self.assertEqual(operation.field.remote_field.limit_choices_to, {'patch_type__in': PATCH_HISTORY_TYPES})


class AdminTests(SimpleTestCase):
    def test_the_collection_filter(self):
        flt = CollectionFilter(RequestFactory().get('/'), {'collection': ['context']}, PatchMessage, None)
        self.assertEqual(flt.lookups(None, None), [(PATCH_HISTORY, 'Patch history'), (CONTEXT, 'Context')])
        queryset = mock.MagicMock()
        flt.queryset(None, queryset)
        queryset.filter.assert_called_once_with(patch_type__in=CONTEXT_TYPES)
        flt = CollectionFilter(RequestFactory().get('/'), {}, PatchMessage, None)
        self.assertIs(flt.queryset(None, queryset), queryset)
        self.assertIn(CollectionFilter, PatchMessageAdmin.list_filter)

    def test_the_times_are_shown_and_not_typed_in(self):
        for name in ('created_at', 'updated_at', 'text_corrected_at'):
            self.assertIn(name, PatchMessageAdmin.readonly_fields)
            self.assertFalse(PatchMessage._meta.get_field(name).editable)

    def test_a_context_message_has_no_history_inlines_unless_it_has_links(self):
        model_admin = PatchMessageAdmin(PatchMessage, admin.site)
        patchers = [mock.patch.object(inline.model, 'objects') for inline in HISTORY_INLINES]
        for patcher in patchers:
            patcher.start().filter.return_value.exists.return_value = False
            self.addCleanup(patcher.stop)
        context = PatchMessage(pk=1, patch_type='news')
        self.assertFalse(set(HISTORY_INLINES) & set(model_admin.get_inlines(None, context)))
        self.assertEqual(model_admin.get_inlines(None, PatchMessage(pk=2, patch_type='hotfix')),
                         model_admin.inlines)
        self.assertEqual(model_admin.get_inlines(None, None), model_admin.inlines)
        HISTORY_INLINES[0].model.objects.filter.return_value.exists.return_value = True
        self.assertEqual(model_admin.get_inlines(None, context), model_admin.inlines)

    def test_missing_messages_show_their_type(self):
        self.assertIn('patch_type', KnownMissingMessageAdmin.list_display)
        self.assertIn('patch_type', KnownMissingMessageAdmin.list_filter)


class ImporterTests(SimpleTestCase):
    def test_the_importer_never_guesses_the_hand_set_types(self):
        for title in ['April 1, 2000', 'Hotfix', 'Press Release', 'News Bit', 'Change notice', 'Developer post',
                      'Producer letter']:
            self.assertNotIn(classify_patch_type(title), ('change_notice', 'developer_post'))
        self.assertIn('set by hand', classify_patch_type.__doc__)


class TextCorrectedTests(SimpleTestCase):
    NOW = datetime.datetime(2027, 1, 5, 12, tzinfo=UTC)

    def saved(self, header='Header', body='Line one\r\nLine two', markdown='Line one'):
        """A message as loaded from the database."""
        message = PatchMessage(pk=3, header=header, body_plaintext=body, body_markdown=markdown,
                               patch_date=datetime.datetime(2001, 3, 1, tzinfo=UTC))
        message._state.adding = False
        message._saved_raw = {'header': header, 'body_plaintext': body}  # as from_db records it
        return message

    def save(self, message, **kwargs):
        with mock.patch.object(models.Model, 'save') as saved, \
                mock.patch('patch.models.timezone.now', return_value=self.NOW):
            message.save(**kwargs)
        return saved.call_args

    def test_a_correction_to_the_text_is_recorded(self):
        message = self.saved()
        message.body_plaintext = 'Line one\r\nLine 2'
        self.save(message)
        self.assertEqual(message.text_corrected_at, self.NOW)

    def test_the_header_counts_too(self):
        message = self.saved()
        message.header = 'Changed'
        self.save(message)
        self.assertEqual(message.text_corrected_at, self.NOW)

    def test_formatting_the_text_is_not_a_correction(self):
        # The Formatted view is the archive's presentation of the text, not the text
        message = self.saved()
        message.body_markdown = '### Changed'
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_saving_with_no_change_records_nothing(self):
        message = self.saved()
        message.expansion = 'kunark'
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_line_endings_are_not_a_correction(self):
        message = self.saved()
        message.body_plaintext = 'Line one\nLine two'
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_space_at_the_end_of_the_text_is_not_a_correction(self):
        # It changes neither the comparison nor the published checksum
        message = self.saved(body='Line one\nLine two')
        message.body_plaintext = 'Line one\r\nLine two \t'
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_a_change_that_changes_the_checksum_is_dated(self):
        # A final line feed added: the same text to compare, but a new published checksum, so it is dated
        message = self.saved()
        message.body_plaintext = 'Line one\nLine two\n'
        self.save(message)
        self.assertEqual(message.text_corrected_at, self.NOW)

    def test_a_new_message_is_not_a_correction(self):
        message = PatchMessage(body_plaintext='Text', patch_date=datetime.datetime(2001, 3, 1, tzinfo=UTC))
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_saved_once_then_saved_again_unchanged_records_nothing_more(self):
        message = self.saved()
        message.body_plaintext = 'New text'
        self.save(message)
        message.text_corrected_at = None
        self.save(message)
        self.assertIsNone(message.text_corrected_at)

    def test_update_fields_include_the_time(self):
        message = self.saved()
        message.header = 'New header'
        call = self.save(message, update_fields=['header'])
        self.assertEqual(set(call.kwargs['update_fields']), {'header', 'text_corrected_at', 'text_sha256'})
        message = self.saved()
        message.header = 'Changed but not saved'
        call = self.save(message, update_fields=['expansion'])
        self.assertEqual(set(call.kwargs['update_fields']), {'expansion'})
        self.assertIsNone(message.text_corrected_at)

    def test_text_not_loaded_is_read_from_the_database(self):
        message = self.saved()
        message._saved_raw = {}  # loaded with only() or defer()
        message.body_plaintext = 'Changed'
        with mock.patch.object(PatchMessage._meta, 'base_manager') as manager:
            manager.filter.return_value.values.return_value.first.return_value = {
                'header': 'Header', 'body_plaintext': 'Line one\r\nLine two', 'body_markdown': 'Line one'}
            self.save(message)
        manager.filter.assert_called_once_with(pk=3)
        self.assertEqual(message.text_corrected_at, self.NOW)

    def test_loading_records_the_text(self):
        names = [f.attname for f in PatchMessage._meta.concrete_fields]
        values = [{'id': 3, 'header': 'H', 'body_plaintext': None}.get(n) for n in names]
        message = PatchMessage.from_db('default', names, values)
        self.assertEqual(message._saved_raw, {'header': 'H', 'body_plaintext': None})

    def test_the_helper_for_data_migrations(self):
        messages = mock.MagicMock()
        messages.update.return_value = 2
        when = datetime.datetime(2027, 2, 1, tzinfo=UTC)
        self.assertEqual(mark_text_corrected(messages, when), 2)
        messages.update.assert_called_once_with(text_corrected_at=when, updated_at=when)


class TimestampsMigrationTests(SimpleTestCase):
    def test_the_times_exist_and_are_empty_by_default(self):
        self.assertTrue(PatchMessage._meta.get_field('created_at').auto_now_add)
        self.assertTrue(PatchMessage._meta.get_field('updated_at').auto_now)
        for name in ('created_at', 'updated_at', 'text_corrected_at'):
            self.assertTrue(PatchMessage._meta.get_field(name).null)

    def test_the_columns_are_added_without_filling_the_messages_already_there(self):
        # Django fills an added auto_now(_add) column with the present time on every row: the database gets
        # plain columns, so the messages already on the site keep no time rather than a made-up one
        (split,) = [op for op in timestamps.Migration.operations
                    if isinstance(op, dj_migrations.SeparateDatabaseAndState)]
        for operation in split.database_operations:
            self.assertFalse(getattr(operation.field, 'auto_now', False) or
                             getattr(operation.field, 'auto_now_add', False), operation.name)
            self.assertFalse(operation.field.has_default())
        self.assertEqual({op.name: (op.field.auto_now, op.field.auto_now_add) for op in split.state_operations},
                         {'created_at': (False, True), 'updated_at': (True, False)})
        added = [op for op in timestamps.Migration.operations if isinstance(op, dj_migrations.AddField)]
        corrected = next(op for op in added if op.name == 'text_corrected_at')
        self.assertFalse(corrected.field.has_default())

    def apps(self, entries):
        objects = mock.MagicMock()
        objects.filter.side_effect = lambda description, patch_type: [
            e for e in entries if e.description == description and e.patch_type == patch_type]
        apps = mock.MagicMock()
        apps.get_model.return_value.objects = objects
        return apps

    def entry(self, description, note):
        return SimpleNamespace(description=description, note=note, patch_type='patch', save=mock.MagicMock())

    def test_the_missing_messages_get_their_types_by_exact_description(self):
        entries = [self.entry(d, n + ' And more.') for d, n, _ in timestamps.MISSING_TYPES]
        timestamps.set_missing_types(self.apps(entries), None)
        self.assertEqual([e.patch_type for e in entries], ['developer_post'] * 6 + ['news', 'news', 'patch'])
        self.assertEqual(sum(e.save.called for e in entries), 8)

    def test_an_entry_whose_note_changed_is_left_alone(self):
        description = timestamps.MISSING_TYPES[0][0]
        entry = self.entry(description, 'A different note')
        timestamps.set_missing_types(self.apps([entry]), None)
        self.assertEqual(entry.patch_type, 'patch')
        entry.save.assert_not_called()

    def test_a_similar_description_is_not_matched(self):
        entry = self.entry('Developer comments on enchanter spell changes, part 3',
                           'A developer post, not a patch message.')
        timestamps.set_missing_types(self.apps([entry]), None)
        self.assertEqual(entry.patch_type, 'patch')


class ReclassifyMigrationTests(SimpleTestCase):
    TEXT = {'1999-10-21-1': 'Listed below are two changes that went up yesterday',
            '2001-01-14-1': "A producer's letter"}

    def message(self, slug, patch_type='news', text=None, variant_of_id=None):
        return SimpleNamespace(pk=slug, slug=slug, patch_type=patch_type, variant_of_id=variant_of_id,
                               body_plaintext=self.TEXT[slug] if text is None else text)

    def apps(self, messages, variants=(), history=()):
        """A migration's apps, with these messages; variants: slugs with other versions; history: slugs linked."""
        by_slug = {m.slug: m for m in messages}
        updates = []

        def filter_(**kwargs):
            qs = mock.MagicMock()
            if 'slug' in kwargs:
                qs.first.return_value = by_slug.get(kwargs['slug'])
            if 'pk' in kwargs:
                qs.update.side_effect = lambda **fields: updates.append((kwargs['pk'], fields))
            if 'variant_of' in kwargs:
                qs.exists.return_value = kwargs['variant_of'].slug in variants
            if 'patch' in kwargs:
                qs.exists.return_value = kwargs['patch'].slug in history
            return qs

        model = mock.MagicMock()
        model.objects.filter.side_effect = filter_
        apps = mock.MagicMock()
        apps.get_model.return_value = model
        return apps, updates

    def moves(self):
        return [('1999-10-21-1', 'news', reclassify.fingerprint(self.TEXT['1999-10-21-1']), 'change_notice'),
                ('2001-01-14-1', 'news', reclassify.fingerprint(self.TEXT['2001-01-14-1']), 'developer_post')]

    def test_the_fingerprint_is_the_repos(self):
        self.assertEqual(reclassify.fingerprint('Hello, World!'), reclassify.fingerprint('hello world'))
        self.assertEqual(len(reclassify.fingerprint('x')), 12)

    def test_messages_as_expected_are_moved(self):
        apps, updates = self.apps([self.message('1999-10-21-1'), self.message('2001-01-14-1')])
        self.assertEqual(reclassify.move(apps, self.moves()), ['1999-10-21-1', '2001-01-14-1'])
        self.assertEqual([(pk, f['patch_type']) for pk, f in updates],
                         [('1999-10-21-1', 'change_notice'), ('2001-01-14-1', 'developer_post')])
        self.assertTrue(all('updated_at' in f for _, f in updates))

    def test_a_message_not_as_expected_is_left_alone(self):
        for message in [self.message('1999-10-21-1', patch_type='patch'),
                        self.message('1999-10-21-1', text='The text was corrected since')]:
            apps, updates = self.apps([message])
            self.assertEqual(reclassify.move(apps, self.moves()[:1]), [])
            self.assertEqual(updates, [])
        apps, updates = self.apps([])  # not on the site
        self.assertEqual(reclassify.move(apps, self.moves()), [])

    def test_a_message_with_versions_does_not_change_collection(self):
        apps, _ = self.apps([self.message('1999-10-21-1')], variants={'1999-10-21-1'})
        self.assertEqual(reclassify.move(apps, self.moves()[:1]), [])
        apps, _ = self.apps([self.message('1999-10-21-1', variant_of_id=4)])
        self.assertEqual(reclassify.move(apps, self.moves()[:1]), [])

    def test_within_a_collection_versions_dont_matter(self):
        apps, _ = self.apps([self.message('2001-01-14-1', variant_of_id=4)], variants={'2001-01-14-1'})
        self.assertEqual(reclassify.move(apps, self.moves()[1:]), ['2001-01-14-1'])  # news to developer post

    def test_a_message_with_history_links_is_not_moved_into_context(self):
        moves = [('1999-10-21-1', 'change_notice', reclassify.fingerprint(self.TEXT['1999-10-21-1']), 'news')]
        apps, _ = self.apps([self.message('1999-10-21-1', patch_type='change_notice')], history={'1999-10-21-1'})
        self.assertEqual(reclassify.move(apps, moves), [])

    def test_undoing_moves_them_back(self):
        apps, updates = self.apps([self.message('1999-10-21-1', patch_type='change_notice')])
        with mock.patch.object(reclassify, 'MOVES', self.moves()):
            reclassify.backwards(apps, None)
        self.assertEqual([(pk, f['patch_type']) for pk, f in updates], [('1999-10-21-1', 'news')])

    def test_the_approved_moves(self):
        moved = {}
        for slug, old, text, new in reclassify.MOVES:
            self.assertEqual(old, 'news', slug)
            self.assertEqual(len(text), 12, slug)
            moved.setdefault(new, []).append(slug)
        self.assertEqual({k: len(v) for k, v in moved.items()},
                         {'change_notice': 13, 'hotfix': 1, 'developer_post': 5})
        self.assertEqual(sorted(moved['developer_post']),
                         ['1999-05-21-1', '2000-03-14-1', '2000-08-31-1', '2001-01-14-1', '2001-09-18-1'])
        self.assertEqual(moved['hotfix'], ['2006-03-15-2'])
        # Left as news for the owner to decide, as they don't clearly pass the rule
        for doubtful in ['1999-08-04-1', '1999-08-10-1', '2005-12-15-1', '2006-01-18-2', '2006-06-08-1',
                         '2007-12-17-1']:
            self.assertNotIn(doubtful, [slug for slug, *_ in reclassify.MOVES])
        self.assertEqual(len({slug for slug, *_ in reclassify.MOVES}), 19)

    def test_it_runs_after_the_history_links_are_limited(self):
        self.assertIn(('patch', '0075_collections_and_timestamps'), reclassify.Migration.dependencies)
        self.assertIn(('items', '0007_patch_history_only'), reclassify.Migration.dependencies)


class BanNoticeTests(SimpleTestCase):
    """Migration 0078: the October 29, 1999 ban notice is news, by the collection rule."""

    def test_it_moves_the_ban_notice_to_news_only(self):
        ban = importlib.import_module('patch.migrations.0078_ban_notice_is_news')
        self.assertEqual(ban.MOVES, [('1999-10-29-1', 'patch', '4254298e4e0b', 'news')])
        self.assertIs(ban.reclassify, reclassify)  # 0076's guarded move

    def test_the_fingerprint_is_of_the_text_as_it_is(self):
        text = ('Today several people were banned for using "Hack" programs and attempting to cheat in EverQuest. '
                'This sort of activity will not be tolerated in EverQuest. We won\'t have mercy on people who try and '
                'cheat. There will be no exceptions. When you are caught, you will be banned on the first offense.'
                '\r\n\r\n- The EverQuest Team')
        self.assertEqual(reclassify.fingerprint(text), '4254298e4e0b')
