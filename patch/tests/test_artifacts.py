"""
Source artifacts: files anyone can fetch byte for byte from a pinned public address. The address rules, linking to
message sources only where it is proven, the manifest kept with the code, registering, the importer's provenance,
and the pages at /artifact/ (private until published, never indexed).
"""
import datetime
import gzip
import hashlib
import io
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.http import Http404, HttpResponse
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import Resolver404, resolve, reverse

from patch import artifact_pages, artifact_registry
from patch.admin import SourceArtifactAdmin
from patch.artifact_registry import (MANIFEST, FetchError, capture_time, github_repository, link_sources,
                                     read_manifest)
from patch.artifacts import (GIT, SAME_CAPTURE, SAME_FILE, SAME_FILE_ON_BRANCH, SAME_PAGE, WAYBACK, address_match,
                             parse_fetch_address, same_address, share_found, wayback_capture)
from patch.models import SourceArtifact
from patch.sitemaps import SITEMAPS

UTC = datetime.timezone.utc
COMMIT = '5953aa1ae8a9e806f22bec1a718d8d6ad7ef5375'
RAW = f'https://raw.githubusercontent.com/nazwadi/patcheq/{COMMIT}/patches-1999.txt'
CAPTURE = 'https://web.archive.org/web/20030928130255id_/http://www.tski.co.jp/baldio/patch/19990607.html'
SHA = 'ab' * 32


def git_artifact(**extra):
    return SourceArtifact(sha256=SHA, size=10, kind=GIT, fetch_url=RAW, repository='nazwadi/patcheq', commit=COMMIT,
                          path='patches-1999.txt', dated=datetime.datetime(2021, 4, 4, tzinfo=UTC), **extra)


def wayback_artifact(**extra):
    return SourceArtifact(sha256='cd' * 32, size=10, kind=WAYBACK, fetch_url=CAPTURE, timestamp='20030928130255',
                          original_url='http://www.tski.co.jp/baldio/patch/19990607.html',
                          dated=datetime.datetime(2003, 9, 28, 13, 2, 55, tzinfo=UTC), **extra)


class FetchAddressTests(SimpleTestCase):
    def test_a_repository_file_at_a_commit(self):
        address = parse_fetch_address(RAW)
        self.assertEqual((address.kind, address.repository, address.commit, address.path),
                         (GIT, 'nazwadi/patcheq', COMMIT, 'patches-1999.txt'))
        nested = parse_fetch_address(f'https://raw.githubusercontent.com/dbsanfte/eq-archives/{COMMIT}/eq-patches/'
                                     f'beta-patch-notes.txt')
        self.assertEqual(nested.path, 'eq-patches/beta-patch-notes.txt')

    def test_a_capture_at_its_full_timestamp(self):
        address = parse_fetch_address(CAPTURE)
        self.assertEqual((address.kind, address.timestamp, address.original_url),
                         (WAYBACK, '20030928130255', 'http://www.tski.co.jp/baldio/patch/19990607.html'))

    def test_only_pinned_addresses(self):
        for url in ['https://raw.githubusercontent.com/nazwadi/patcheq/master/patches-1999.txt',  # a branch moves
                    f'https://raw.githubusercontent.com/nazwadi/patcheq/{COMMIT[:12]}/patches-1999.txt',
                    f'https://github.com/nazwadi/patcheq/blob/{COMMIT}/patches-1999.txt',  # a page, not the bytes
                    'https://web.archive.org/web/2003id_/http://www.tski.co.jp/baldio/',  # resolved to the nearest
                    'https://web.archive.org/web/20030928130255/http://www.tski.co.jp/',  # with the banner
                    'http://web.archive.org/web/20030928130255id_/http://www.tski.co.jp/',
                    'https://example.org/file.txt', '']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_fetch_address(url)


class SameAddressTests(SimpleTestCase):
    def test_the_standard_form_only(self):
        self.assertTrue(same_address('http://www.tski.co.jp:80/baldio/patch/19990607.html',
                                     'http://WWW.tski.co.jp/baldio/patch/19990607.html'))
        self.assertTrue(same_address('HTTP://neriak.com/a?b+c', 'http://neriak.com/a?b+c#top'))
        self.assertTrue(same_address('http://neriak.com', 'http://neriak.com/'))

    def test_different_pages_stay_different(self):
        for a, b in [('http://www.neriak.com/', 'http://neriak.com/'), ('http://a.com/x/', 'http://a.com/x'),
                     ('http://a.com/x', 'https://a.com/x'), ('http://a.com/p?General', 'http://a.com/p?Other'),
                     ('http://a.com:8080/x', 'http://a.com/x'), ('', '')]:
            with self.subTest(a=a, b=b):
                self.assertFalse(same_address(a, b))

    def test_any_capture_address(self):
        self.assertEqual(wayback_capture('http://web.archive.org/web/20020812174059fw_/http://www4.big.or.jp/x.html'),
                         ('20020812174059', 'http://www4.big.or.jp/x.html'))
        self.assertEqual(wayback_capture('https://web.archive.org/web/2011/forums.station.sony.com/eq/'),
                         ('2011', 'http://forums.station.sony.com/eq/'))
        self.assertIsNone(wayback_capture('http://www.tski.co.jp/baldio/'))


class AddressMatchTests(SimpleTestCase):
    def test_a_repository_file(self):
        artifact = git_artifact()
        self.assertEqual(address_match(artifact, f'https://github.com/nazwadi/patcheq/blob/{COMMIT}/patches-1999.txt'),
                         (SAME_FILE, ''))
        self.assertEqual(address_match(artifact, 'https://github.com/Nazwadi/PatchEQ/blob/master/patches-1999.txt#L5'),
                         (SAME_FILE_ON_BRANCH, 'master'))
        for url in ['https://github.com/nazwadi/patcheq/blob/2cd7e198e24d/patches-1999.txt',  # another commit
                    'https://github.com/nazwadi/patcheq/blob/master/patches-2000-1.txt',
                    'https://github.com/someone/patcheq/blob/master/patches-1999.txt',
                    'https://example.org/patches-1999.txt', '']:
            with self.subTest(url=url):
                self.assertIsNone(address_match(artifact, url))

    def test_a_capture(self):
        artifact = wayback_artifact()
        self.assertEqual(address_match(artifact, 'http://web.archive.org/web/20030928130255/http://www.tski.co.jp:80/'
                                                 'baldio/patch/19990607.html'), (SAME_CAPTURE, ''))
        self.assertEqual(address_match(artifact, 'http://www.tski.co.jp:80/baldio/patch/19990607.html'),
                         (SAME_PAGE, ''))
        for url in ['http://web.archive.org/web/20100118145511/http://www.tski.co.jp/baldio/patch/19990607.html',
                    'http://www.tski.co.jp/baldio/patch/19990613.html', 'http://tski.co.jp/baldio/patch/19990607.html']:
            with self.subTest(url=url):
                self.assertIsNone(address_match(artifact, url))


class TextFoundTests(SimpleTestCase):
    TEXT = 'Fixed a bug where the Necromancer spell Feign Death would fail when cast in the Plane of Fear.'

    def test_the_whole_text_in_a_page_with_markup(self):
        page = (b'<html><head><meta charset="iso-8859-1"><style>p {}</style><script>var x="bug";</script></head>'
                b'<body><p>Fixed a <b>bug</b> where the Necromancer spell<br>Feign Death would fail when cast in '
                b'the Plane of Fear.</p></body></html>')
        self.assertEqual(share_found(self.TEXT, page), 1.0)

    def test_one_changed_word_loses_only_its_runs(self):
        page = self.TEXT.replace('Necromancer', 'Shadowknight').encode()
        share = share_found(self.TEXT, page)
        self.assertGreater(share, 0.5)
        self.assertLess(share, 1.0)

    def test_text_not_there(self):
        self.assertEqual(share_found(self.TEXT, b'<p>News about the Fan Faire.</p>'), 0.0)
        self.assertEqual(share_found('', b'anything'), 0.0)

    def test_a_short_text_must_appear_whole(self):
        self.assertEqual(share_found('Servers are up.', b'<p>All servers are up.</p>'), 1.0)
        self.assertEqual(share_found('Servers are up.', b'<p>Servers are down.</p>'), 0.0)

    def test_a_capture_kept_gzip_compressed_is_read_decompressed(self):
        # Some forum captures come back from the Internet Archive as the gzip bytes the forum sent
        page = gzip.compress(f'<p>{self.TEXT}</p>'.encode())
        self.assertEqual(share_found(self.TEXT, page), 1.0)
        self.assertEqual(share_found(self.TEXT, b'\x1f\x8b not really gzip'), 0.0)


class ManifestTests(SimpleTestCase):
    def test_the_manifest_kept_with_the_code(self):
        rows = read_manifest()
        self.assertTrue(rows)
        urls = [row.fetch_url for row in rows]
        self.assertEqual(len(urls), len(set(urls)))
        kinds = {}
        for row in rows:
            with self.subTest(url=row.fetch_url):
                address = parse_fetch_address(row.fetch_url)
                kinds[address.kind] = kinds.get(address.kind, 0) + 1
                self.assertRegex(row.sha256, r'^[0-9a-f]{64}$')
                self.assertGreater(row.size, 0)
                self.assertIsNotNone(row.dated.tzinfo)
                if address.kind == WAYBACK:  # a capture is dated by its own timestamp
                    self.assertEqual(row.dated, capture_time(address.timestamp))
                # Only the owner's patcheq and Dolalin's eq-archives, and the Baldio, neriak.com and forum thread
                # captures
                self.assertTrue(address.repository in ('nazwadi/patcheq', 'dbsanfte/eq-archives')
                                or 'tski.co.jp' in address.original_url or 'neriak.com' in address.original_url
                                or address.original_url.startswith('https://forums.everquest.com/index.php?threads/'))
        self.assertEqual(set(kinds), {GIT, WAYBACK})
        # patcheq's patches-1999.txt and Dolalin's patch-notes.txt, as checked against Bastion and earlier reads
        shas = {row.sha256 for row in rows}
        self.assertIn('883bcade4e057de0f3efe73674bca0556f47ce6070ce9f3890569819ea9b6619', shas)
        self.assertIn('83a14df2ff6c8ba44b49cf55b7f6653cef490c7895aefcec2db46c3ff68819c5', shas)

    def test_a_row_must_be_pinned_and_dated(self):
        import tempfile
        for line in [f'https://raw.githubusercontent.com/o/r/master/f.txt\t{SHA}\t1\t2020-01-01T00:00:00+00:00',
                     f'{RAW}\t{SHA}\t1\t2020-01-01T00:00:00', f'{RAW}\t{SHA}']:
            with self.subTest(line=line), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'm.tsv'
                path.write_text(f'fetch_url\tsha256\tsize\tdated\tsource\tnote\n# a comment\n{line}\n')
                with self.assertRaises(ValueError):
                    read_manifest(path)


class FetchTests(SimpleTestCase):
    def setUp(self):
        patcher = mock.patch.object(artifact_registry.time, 'sleep')
        self.sleep = patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_redirect_is_an_error(self):
        error = urllib.error.HTTPError(CAPTURE, 302, 'Found', {'Location': 'https://web.archive.org/web/2004id_/x'}, None)
        with mock.patch.object(artifact_registry._opener, 'open', side_effect=error):
            with self.assertRaisesRegex(FetchError, 'redirects to https://web.archive.org/web/2004id_/x'):
                artifact_registry.fetch(CAPTURE)

    def test_busy_answers_are_retried_with_a_growing_wait(self):
        busy = urllib.error.HTTPError(CAPTURE, 503, 'Busy', {}, None)
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'bytes'
        with mock.patch.object(artifact_registry._opener, 'open', side_effect=[busy, busy, response]) as opened:
            self.assertEqual(artifact_registry.fetch(CAPTURE), b'bytes')
        self.assertEqual(opened.call_count, 3)
        request = opened.call_args.args[0]
        self.assertEqual(request.get_header('User-agent'), artifact_registry.USER_AGENT)
        self.assertNotIn('@', artifact_registry.USER_AGENT)  # no one's address goes out


class RecordTests(SimpleTestCase):
    def test_new_bytes_are_recorded_from_their_address(self):
        with mock.patch('patch.models.SourceArtifact') as model:
            model.objects.filter.return_value.first.return_value = None
            entry = artifact_registry.record(SHA, 10, CAPTURE, capture_time('20030928130255'))
        self.assertTrue(entry.created)
        kwargs = model.call_args.kwargs
        self.assertEqual((kwargs['kind'], kwargs['timestamp'], kwargs['original_url']),
                         (WAYBACK, '20030928130255', 'http://www.tski.co.jp/baldio/patch/19990607.html'))
        model.return_value.full_clean.assert_called_once_with()

    def test_the_same_bytes_elsewhere_are_noted_and_nothing_is_replaced(self):
        existing = SimpleNamespace(size=10, fetch_url=CAPTURE, also_at='', dated=capture_time('20030928130255'),
                                   source_id=None, save=mock.MagicMock())
        other = 'https://web.archive.org/web/20100118145511id_/http://www.tski.co.jp/baldio/patch/19990607.html'
        with mock.patch('patch.models.SourceArtifact') as model:
            model.objects.filter.return_value.first.return_value = existing
            entry = artifact_registry.record(SHA, 10, other, capture_time('20100118145511'))
            self.assertFalse(entry.created)
            self.assertEqual(existing.also_at, other)
            self.assertEqual(existing.fetch_url, CAPTURE)
            entry = artifact_registry.record(SHA, 10, CAPTURE, capture_time('20100118145511'))
        self.assertEqual([c[0] for c in entry.conflicts], ['dated'])


class LinkTests(SimpleTestCase):
    def source(self, pk, url, body='Fixed a bug where the spell would fail when cast.'):
        return SimpleNamespace(pk=pk, url=url, name='Baldio', patch_message=SimpleNamespace(slug=f'm{pk}',
                                                                                          body_plaintext=body))

    def link(self, artifact, sources, data=None, fetched=None):
        holder = SimpleNamespace(kind=artifact.kind, repository=artifact.repository, commit=artifact.commit,
                                 path=artifact.path, timestamp=artifact.timestamp, original_url=artifact.original_url,
                                 sha256=artifact.sha256, fetch_url=artifact.fetch_url, copies=mock.MagicMock())
        holder.copies.values_list.return_value = []
        out = []
        with mock.patch('patch.models.PatchSource') as model, \
                mock.patch.object(artifact_registry, 'fetch', return_value=fetched) as fetch:
            model.objects.exclude.return_value.select_related.return_value = sources
            added = link_sources([SimpleNamespace(artifact=holder, data=data)], out.append)
        return added, holder.copies.add.call_args_list, out, fetch

    def test_a_capture_of_a_page_only_with_the_text_in_it(self):
        page_url = 'http://www.tski.co.jp/baldio/patch/19990607.html'
        data = b'<p>Fixed a bug where the spell would fail when cast.</p>'
        sources = [self.source(1, page_url), self.source(2, page_url, body='Something else entirely was said here.')]
        added, calls, out, _ = self.link(wayback_artifact(), sources, data)
        self.assertEqual(added, 1)
        self.assertEqual([c.args[0].pk for c in calls], [1])
        self.assertIn('100% of the text found', out[0])

    def test_without_its_bytes_a_page_is_not_linked(self):
        added, _, _, _ = self.link(wayback_artifact(), [self.source(1, 'http://www.tski.co.jp/baldio/patch/19990607.html')])
        self.assertEqual(added, 0)

    def test_a_file_on_a_branch_only_if_the_branch_has_these_bytes(self):
        url = 'https://github.com/nazwadi/patcheq/blob/master/patches-1999.txt'
        artifact = git_artifact()
        artifact.sha256 = hashlib.sha256(b'same').hexdigest()
        added, _, _, fetch = self.link(artifact, [self.source(1, url), self.source(2, url)], fetched=b'same')
        self.assertEqual(added, 2)
        fetch.assert_called_once_with('https://raw.githubusercontent.com/nazwadi/patcheq/master/patches-1999.txt')
        added, _, out, _ = self.link(artifact, [self.source(1, url)], fetched=b'changed since')
        self.assertEqual(added, 0)
        self.assertIn('master has other bytes now', out[0])


class GitFactsTests(SimpleTestCase):
    def test_the_repository_from_its_remote(self):
        for remote in ['https://github.com/nazwadi/patcheq.git', 'https://github.com/nazwadi/patcheq',
                       'git@github.com:nazwadi/patcheq.git', 'ssh://git@github.com/nazwadi/patcheq.git']:
            with self.subTest(remote=remote):
                self.assertEqual(github_repository(remote), 'nazwadi/patcheq')
        self.assertEqual(github_repository('https://gitlab.com/nazwadi/patcheq.git'), '')

    def test_a_file_that_differs_from_its_commit_is_not_pinned(self):
        answers = {('rev-parse', '--show-toplevel'): '/clone', ('remote', 'get-url', 'origin'):
                   'https://github.com/nazwadi/patcheq.git'}

        def git(top, *args):
            if args in answers:
                return answers[args]
            if args[0] == 'log':
                return f'{COMMIT} 2021-04-03T20:19:14-04:00'
            if args[0] == 'rev-parse':
                return 'blob-committed'
            if args[0] == 'hash-object':
                return 'blob-edited'
            return 'origin/master'
        with mock.patch.object(artifact_registry, '_git', side_effect=git):
            facts = artifact_registry.git_file_facts(Path('/clone/patches-1999.txt'))
        self.assertIn('differs', facts['problem'])

    def test_a_clean_committed_pushed_file(self):
        def git(top, *args):
            return {'rev-parse': '/clone', 'remote': 'git@github.com:nazwadi/patcheq.git',
                    'log': f'{COMMIT} 2021-04-03T20:19:14-04:00', 'hash-object': 'blob',
                    'branch': '  origin/master'}.get(args[0]) if args[:2] != ('rev-parse', f'{COMMIT}:patches-1999.txt') \
                else 'blob'
        with mock.patch.object(artifact_registry, '_git', side_effect=git):
            facts = artifact_registry.git_file_facts(Path('/clone/patches-1999.txt'))
        self.assertEqual(facts['fetch_url'], RAW)
        self.assertEqual(facts['dated'].isoformat(), '2021-04-03T20:19:14-04:00')


class ImporterProvenanceTests(SimpleTestCase):
    def test_each_file_read_is_registered_and_each_message_added_records_it(self):
        from patch.management.commands import import_patches
        command = import_patches.Command(stdout=io.StringIO())
        with mock.patch.object(import_patches, 'git_file_facts', side_effect=[
                {'problem': 'it is not committed'},
                {'fetch_url': RAW, 'dated': datetime.datetime(2021, 4, 4, tzinfo=UTC), 'repository': 'nazwadi/patcheq',
                 'commit': COMMIT}]), \
                mock.patch.object(import_patches, 'record') as record, \
                mock.patch.object(Path, 'read_bytes', return_value=b'bytes'):
            record.return_value = SimpleNamespace(artifact='the artifact', created=True, conflicts=[])
            artifacts = command.register_files([Path('/x/patches-2000-1.txt'), Path('/x/patches-1999.txt')])
        self.assertEqual(artifacts, {'patches-1999.txt': 'the artifact'})
        record.assert_called_once_with(hashlib.sha256(b'bytes').hexdigest(), 5, RAW,
                                       datetime.datetime(2021, 4, 4, tzinfo=UTC))
        self.assertIn('patches-2000-1.txt: SHA-256', command.stdout.getvalue())
        self.assertIn('not registered', command.stdout.getvalue())


class ModelTests(SimpleTestCase):
    def test_address_and_labels(self):
        artifact = git_artifact()
        self.assertEqual(artifact.get_absolute_url(), f'/artifact/{SHA}/')
        self.assertEqual(artifact.label, 'patcheq/patches-1999.txt')
        self.assertEqual(artifact.viewer_url, f'https://github.com/nazwadi/patcheq/blob/{COMMIT}/patches-1999.txt')
        capture = wayback_artifact()
        self.assertEqual(capture.label, 'http://www.tski.co.jp/baldio/patch/19990607.html')
        self.assertEqual(capture.viewer_url, 'https://web.archive.org/web/20030928130255/'
                                             'http://www.tski.co.jp/baldio/patch/19990607.html')

    def test_private_by_default(self):
        self.assertFalse(SourceArtifact._meta.get_field('published').default)

    def test_the_fetched_facts_are_not_editable(self):
        for name in ('sha256', 'size', 'kind', 'fetch_url', 'commit', 'timestamp', 'dated'):
            self.assertFalse(SourceArtifact._meta.get_field(name).editable)


class AddressTests(SimpleTestCase):
    def test_site_level_addresses(self):
        self.assertEqual(reverse('artifact:index'), '/artifact/')
        self.assertEqual(resolve(f'/artifact/{SHA}/').func, artifact_pages.artifact_detail)
        self.assertEqual(resolve(f'/artifact/{SHA.upper()}/').func, artifact_pages.artifact_detail)
        for path in (f'/artifact/{SHA[:63]}/', f'/artifact/{SHA}g/', '/artifact/patches-1999.txt/'):
            with self.subTest(path=path), self.assertRaises(Resolver404):
                resolve(path)

    def test_not_in_the_sitemap(self):
        self.assertNotIn('artifacts', SITEMAPS)
        for sitemap in SITEMAPS.values():
            self.assertNotIn('Artifact', sitemap.__name__)


def request(path='/', staff=False):
    req = RequestFactory().get(path)
    req.user = SimpleNamespace(is_authenticated=True, is_staff=True) if staff else AnonymousUser()
    return req


@override_settings(SITE_URL='https://archive.example.org/')
class PageTests(SimpleTestCase):
    def test_only_published_files_for_visitors_and_all_for_staff(self):
        with mock.patch.object(artifact_pages, 'SourceArtifact') as model:
            artifact_pages.visible_artifacts(AnonymousUser())
            model.objects.all.return_value.filter.assert_called_once_with(published=True)
            model.reset_mock()
            artifact_pages.visible_artifacts(SimpleNamespace(is_authenticated=True, is_staff=True))
            model.objects.all.return_value.filter.assert_not_called()

    def test_upper_case_redirects_to_the_one_address(self):
        response = artifact_pages.artifact_detail(request(), SHA.upper())
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], f'/artifact/{SHA}/')

    def test_a_private_or_unknown_file_is_a_404(self):
        with mock.patch.object(artifact_pages, 'visible_artifacts') as visible:
            visible.return_value.select_related.return_value.filter.return_value.first.return_value = None
            with self.assertRaises(Http404):
                artifact_pages.artifact_detail(request(), SHA)

    def test_the_page_is_never_indexed(self):
        artifact = wayback_artifact(published=True)
        with mock.patch.object(artifact_pages, 'visible_artifacts') as visible, \
                mock.patch.object(SourceArtifact, 'copies'), mock.patch.object(SourceArtifact, 'imports'), \
                mock.patch.object(SourceArtifact, 'other_copies', return_value=[]), \
                mock.patch.object(artifact_pages, '_credited_source_ids', return_value=set()), \
                mock.patch.object(artifact_pages, 'render', return_value=HttpResponse()) as rendered:
            visible.return_value.select_related.return_value.filter.return_value.first.return_value = artifact
            response = artifact_pages.artifact_detail(request(), artifact.sha256)
        self.assertEqual(response['X-Robots-Tag'], 'noindex, follow')
        context = rendered.call_args.args[2]
        self.assertEqual(context['robots'], 'noindex, follow')
        self.assertEqual(context['canonical_url'], f'https://archive.example.org/artifact/{"cd" * 32}/')
        self.assertEqual(context['verify_command'], f'curl -sfS {CAPTURE} | sha256sum')

    def test_the_command_quotes_an_address_the_shell_would_read(self):
        artifact = wayback_artifact()
        artifact.fetch_url = ('https://web.archive.org/web/20001016133922id_/http://www.neriak.com/cgi-bin/cgiwrap/'
                              'pazuzu/powernews.cgi?General+Everquest+News')
        self.assertEqual(artifact_pages.verify_command(artifact), f"curl -sfS '{artifact.fetch_url}' | sha256sum")

    def test_the_page_gives_checksum_address_command_and_messages(self):
        artifact = wayback_artifact(published=False, source=None)
        message = SimpleNamespace(title='June 7, 1999', get_absolute_url=lambda: '/patch/view/1999-06-07-1')
        copy = SimpleNamespace(patch_message=message, is_credited=True, name='Baldio')
        html = render_to_string('patch/artifact.html', {
            'artifact': artifact, 'copies': [copy], 'imports': [], 'other_copies': [], 'also_at': [],
            'verify_command': artifact_pages.verify_command(artifact), 'robots': 'noindex, follow',
            'canonical_url': 'x', 'breadcrumbs': ''})
        self.assertIn('<meta name="robots" content="noindex, follow">', html)
        self.assertIn(artifact.sha256, html)
        self.assertIn(artifact.fetch_url, html)
        self.assertIn(f'curl -sfS {CAPTURE} | sha256sum', html)
        self.assertIn('earliest copy found, Baldio', html)
        self.assertIn('Private: only staff see this page', html)
        self.assertIn('September 28, 2003, 13:02 UTC', html)

    def test_the_message_page_links_a_source_to_its_pinned_copy(self):
        file = wayback_artifact()
        source = SimpleNamespace(artifacts=SimpleNamespace(all=lambda: [file]))
        html = render_to_string('patch/includes/pinned_copies.html', {'copy_source': source})
        self.assertIn(f'href="/artifact/{"cd" * 32}/"', html)
        self.assertIn('Pinned copy</a>', html)
        empty = SimpleNamespace(artifacts=SimpleNamespace(all=lambda: []))
        self.assertEqual(render_to_string('patch/includes/pinned_copies.html', {'copy_source': empty}).strip(), '')


class AdminTests(SimpleTestCase):
    def test_added_only_from_fetched_bytes(self):
        model_admin = SourceArtifactAdmin(SourceArtifact, admin.site)
        self.assertFalse(model_admin.has_add_permission(RequestFactory().get('/')))
        for name in ('sha256', 'size', 'fetch_url', 'commit', 'dated'):
            self.assertIn(name, model_admin.readonly_fields)
        self.assertEqual(model_admin.actions, ['publish', 'make_private'])
