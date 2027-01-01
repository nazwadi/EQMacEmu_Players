"""The listing pages at fixed addresses (years, topics, sources), the sitemap, robots.txt and patch_archive_urls."""
import datetime
import re
from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.http import Http404
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import Resolver404, resolve, reverse

from EQMacEmu_Players.urls import robots_txt
from patch import checks, listing, sitemaps, views
from patch.models import PATCH_TYPE_CHOICES, PatchMessage

SITE = 'https://archive.example.org'


def row(slug, title=None, patch_type='patch', source=None, url=None, year=None):
    """A message as message_rows gives it."""
    day = datetime.date.fromisoformat(slug[:10])
    return SimpleNamespace(
        slug=slug, title=title or f'Message {slug}', patch_year=year or day.year,
        patch_date=datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc),
        get_patch_type_display=lambda: dict(PATCH_TYPE_CHOICES)[patch_type], patch_type=patch_type,
        credited_name=source, credited_url=url,
    )


def get(view, path, *args):
    request = RequestFactory().get(path)
    request.user = AnonymousUser()
    return view(request, *args)


def view_slugs(html):
    return re.findall(r'href="/patch/view/([^"/]+)"', html)


def canonical(html):
    return re.findall(r'<link rel="canonical" href="([^"]+)">', html)


class ListedMessagesTests(SimpleTestCase):
    def test_every_message_in_date_order(self):
        qs = listing.listed_messages()
        self.assertIs(qs.model, PatchMessage)
        self.assertEqual(qs.query.order_by, ('patch_date', 'patch_number_this_date'))
        self.assertFalse(qs.query.where)  # every message, for now

    def test_listings_read_the_messages_through_it(self):
        messages = mock.MagicMock()
        messages.values_list.return_value = [(1999, 'patch'), (2001, 'news'), (1999, 'change_notice')]
        with mock.patch.object(listing, 'listed_messages', return_value=messages) as listed:
            self.assertEqual(listing.listed_years(), [{'year': 1999, 'count': 2, 'history': 2, 'context': 0},
                                                      {'year': 2001, 'count': 1, 'history': 0, 'context': 1}])
        listed.assert_called_once_with()
        messages.values_list.assert_called_once_with('patch_year', 'patch_type')

    def sources(self, names, keys):
        messages = mock.MagicMock()
        messages.annotate.return_value.exclude.return_value.values_list.return_value = names
        with mock.patch.object(listing, 'listed_messages', return_value=messages), \
                mock.patch.object(listing, 'source_page_keys', return_value=keys) as page_keys:
            return listing.listed_sources(), page_keys

    def test_sources_are_counted_by_credited_source_with_their_stored_keys(self):
        found, page_keys = self.sources(
            ['Allakhazam', 'Usenet: alt.games.everquest', 'Allakhazam'],
            {'Allakhazam': 'allakhazam', 'Usenet: alt.games.everquest': 'usenet-renamed-key'})
        self.assertEqual(found, [
            {'key': 'allakhazam', 'name': 'Allakhazam', 'count': 2},
            # the stored key, whatever the name would give today
            {'key': 'usenet-renamed-key', 'name': 'Usenet: alt.games.everquest', 'count': 1},
        ])
        self.assertEqual(set(page_keys.call_args.args[0]), {'Allakhazam', 'Usenet: alt.games.everquest'})

    def test_a_source_without_a_profile_has_no_key(self):
        found, _ = self.sources(['Allakhazam', 'Allakhazam', 'A new site'], {'Allakhazam': 'allakhazam'})
        self.assertEqual(found, [{'key': 'allakhazam', 'name': 'Allakhazam', 'count': 2},
                                 {'key': None, 'name': 'A new site', 'count': 1}])

    def test_sources_without_pages(self):
        with mock.patch.object(listing, 'listed_sources', return_value=[
                {'key': 'allakhazam', 'name': 'Allakhazam', 'count': 3},
                {'key': None, 'name': 'zeta.example', 'count': 2}, {'key': None, 'name': 'Beta site', 'count': 1}]):
            self.assertEqual(listing.sources_without_pages(), ['Beta site', 'zeta.example'])

    def test_source_page_keys_read_the_profiles(self):
        with mock.patch.object(listing.SourceProfile, 'objects') as objects:
            objects.all.return_value.filter.return_value.values_list.return_value = [('Allakhazam', 'allakhazam')]
            self.assertEqual(listing.source_page_keys({'Allakhazam'}), {'Allakhazam': 'allakhazam'})
        objects.all.return_value.filter.assert_called_once_with(name__in=['Allakhazam'])


class SourceLinkTests(SimpleTestCase):
    def test_a_source_with_a_page_links_to_it(self):
        self.assertEqual(listing.source_link('eqic.net', 'eqic-net'), '/patch/source/eqic-net/')

    def test_a_source_without_a_page_links_to_the_search_filter(self):
        self.assertEqual(listing.source_link('A new site: forum', None), '/patch/?source=A+new+site%3A+forum')

    def test_message_rows_link_each_source(self):
        rows = [row('1999-03-01-1', source='Allakhazam'), row('1999-03-02-1', source='A new site'),
                row('1999-03-03-1')]
        messages = mock.MagicMock()
        messages.annotate.return_value.defer.return_value = rows
        with mock.patch.object(listing, 'source_page_keys', return_value={'Allakhazam': 'allakhazam'}):
            found = listing.message_rows(messages)
        self.assertEqual([r.credited_url for r in found],
                         ['/patch/source/allakhazam/', '/patch/?source=A+new+site', None])


class SourcesWithoutPagesCheckTests(SimpleTestCase):
    def test_runs_only_when_the_database_is_asked_for(self):
        with mock.patch.object(listing, 'sources_without_pages') as without:
            self.assertEqual(checks.check_source_pages(databases=None), [])
            self.assertEqual(checks.check_source_pages(databases=set()), [])
        without.assert_not_called()

    def test_warns_of_each_source_without_a_page(self):
        with mock.patch.object(listing, 'sources_without_pages', return_value=['A new site']):
            found = checks.check_source_pages(databases={'default'})
        self.assertEqual([w.id for w in found], ['patch.W001'])
        self.assertIn('"A new site"', found[0].msg)

    def test_nothing_to_report(self):
        with mock.patch.object(listing, 'sources_without_pages', return_value=[]):
            self.assertEqual(checks.check_source_pages(databases={'default'}), [])

    def test_is_a_database_check(self):
        from django.core.checks import registry
        self.assertIn(checks.check_source_pages, registry.registry.get_checks())
        self.assertIn('database', checks.check_source_pages.tags)


class AddressTests(SimpleTestCase):
    def test_addresses(self):
        self.assertEqual(reverse('patch:years'), '/patch/year/')
        self.assertEqual(reverse('patch:year', kwargs={'year': 1999}), '/patch/year/1999/')
        self.assertEqual(reverse('patch:topic', kwargs={'slug': 'class-changes'}), '/patch/topic/class-changes/')
        self.assertEqual(reverse('patch:topic_root'), '/patch/topic/')
        self.assertEqual(reverse('patch:source', kwargs={'key': 'eqic-net'}), '/patch/source/eqic-net/')
        self.assertEqual(reverse('patch:tag_root'), '/patch/tag/')
        self.assertEqual(reverse('patch:source_root'), '/patch/source/')

    def test_each_address_goes_to_its_page(self):
        for path, name in [('/patch/topics/', 'topics'), ('/patch/coverage/', 'coverage'),
                           ('/patch/trends/', 'trends'), ('/patch/feed/', 'feed'),
                           ('/patch/export/json/', 'export_json'), ('/patch/view/1999-04-29-1', 'view'),
                           ('/patch/view/1999-04-29-1/', 'view_with_slash'),
                           ('/patch/view/1999-04-29-1/raw/', 'raw'),
                           ('/patch/view/1999-04-29-1/correction/', 'correction'),
                           ('/patch/compare/a/b/', 'compare'), ('/patch/year/', 'years'),
                           ('/patch/year/1999/', 'year'), ('/patch/tag/', 'tag_root'),
                           ('/patch/topic/', 'topic_root'), ('/patch/topic/spells/', 'topic'),
                           ('/patch/tag/class_changes/', 'tag_moved'),
                           ('/patch/source/', 'source_root')]:
            self.assertEqual(resolve(path).url_name, name, path)

    def test_the_old_year_addresses_are_gone(self):
        for path in ['/patch/years/', '/patch/1999/', '/patch/year/1999', '/patch/year/x/']:
            with self.assertRaises(Resolver404):
                resolve(path)


class RootRedirectTests(SimpleTestCase):
    def test_topic_root_goes_to_the_topics(self):
        response = get(listing.topic_root, '/patch/topic/')
        self.assertEqual((response.status_code, response['Location']), (302, '/patch/topics/'))

    def test_the_old_tag_root_moved_for_good(self):
        response = get(listing.tag_root, '/patch/tag/')
        self.assertEqual((response.status_code, response['Location']), (301, '/patch/topics/'))

    def test_the_old_topic_addresses_moved_for_good_with_their_new_slugs(self):
        for old, new in [('bugfix', 'bug-fixes'), ('class_changes', 'class-changes'),
                         ('server', 'server-infrastructure'), ('spells', 'spells')]:
            response = get(listing.tag_moved, f'/patch/tag/{old}/', old)
            self.assertEqual((response.status_code, response['Location']), (301, f'/patch/topic/{new}/'), old)

    def test_a_retired_topics_addresses_moved_for_good_to_the_topics(self):
        """New Content, retired in 0086: its first address and its topic page go to the topics page."""
        response = get(listing.tag_moved, '/patch/tag/content/', 'content')
        self.assertEqual((response.status_code, response['Location']), (301, '/patch/topics/'))
        response = get(listing.topic, '/patch/topic/new-content/', 'new-content')
        self.assertEqual((response.status_code, response['Location']), (301, '/patch/topics/'))

    def test_source_root_goes_to_the_coverage_pages_sources(self):
        response = get(listing.source_root, '/patch/source/')
        self.assertEqual((response.status_code, response['Location']), (302, '/patch/coverage/#sources'))

    def test_the_coverage_page_has_the_sources_anchor(self):
        from django.template.loader import get_template
        self.assertIn('id="sources"', get_template('patch/coverage.html').template.source)


@override_settings(SITE_URL=SITE + '/')
class YearsPageTests(SimpleTestCase):
    def test_lists_every_year_with_its_count(self):
        with mock.patch.object(listing, 'listed_years',
                               return_value=[{'year': 1999, 'count': 3, 'history': 3, 'context': 0},
                                             {'year': 2001, 'count': 2, 'history': 1, 'context': 1}]), \
                mock.patch.object(listing, 'release_mark', return_value=None):
            response = get(listing.years, '/patch/year/')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn('<a href="/patch/year/1999/">1999</a>', html)
        self.assertIn('<a href="/patch/year/2001/">2001</a>', html)
        self.assertIn('5 messages in all', html)
        self.assertEqual(canonical(html), [SITE + '/patch/year/'])


@override_settings(SITE_URL=SITE + '/')
class YearPageTests(SimpleTestCase):
    YEARS = [{'year': 1999, 'count': 2}, {'year': 2001, 'count': 1}, {'year': 2002, 'count': 1}]

    def get(self, year, rows=()):
        with mock.patch.object(listing, 'listed_years', return_value=self.YEARS), \
                mock.patch.object(listing, 'listed_messages') as listed, \
                mock.patch.object(listing, 'release_mark', return_value=None), \
                mock.patch.object(listing, 'message_rows', return_value=list(rows)) as message_rows:
            response = get(listing.year, f'/patch/year/{year}/', year)
        return response, listed, message_rows

    def test_lists_the_years_messages(self):
        rows = [row('2001-03-01-1', patch_type='hotfix', source='Allakhazam', url='/patch/source/allakhazam/'),
                row('2001-04-01-1', source='A new site', url='/patch/?source=A+new+site'),
                row('2001-05-02-1', patch_type='press_release')]
        response, listed, _ = self.get(2001, rows)
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        listed.return_value.filter.assert_called_once_with(patch_year=2001)
        self.assertEqual(view_slugs(html), ['2001-03-01-1', '2001-04-01-1', '2001-05-02-1'])
        self.assertIn('Hotfix', html)
        self.assertIn('Press Release', html)
        self.assertIn('<a href="/patch/source/allakhazam/">Allakhazam</a>', html)
        self.assertIn('<a href="/patch/?source=A+new+site">A new site</a>', html)  # no page: the search filter
        self.assertIn('No source yet', html)
        self.assertIn('Mar 1, 2001', html)

    def test_the_rows_are_not_shown_as_site_notices(self):
        # The site template shows each item of a 'messages' context variable (Django's messages framework) as a
        # dismissible banner, so the list must not be passed under that name
        response, _, _ = self.get(2001, [row('2001-03-01-1'), row('2001-04-01-1')])
        self.assertNotIn('alert-dismissible', response.content.decode())

    def test_canonical_from_site_url(self):
        html = self.get(2001, [row('2001-03-01-1')])[0].content.decode()
        self.assertEqual(canonical(html), [SITE + '/patch/year/2001/'])

    def test_the_first_row_of_each_date_has_its_dates_id(self):
        rows = [row('2001-03-01-1'), row('2001-03-01-2'), row('2001-03-05-1'), row('2001-03-05-2'),
                row('2001-04-01-1')]
        html = self.get(2001, rows)[0].content.decode()
        ids = re.findall(r'<tr id="([^"]+)">', html)
        self.assertEqual(ids, ['d-2001-03-01', 'd-2001-03-05', 'd-2001-04-01'])
        self.assertEqual(html.count('<tr>'), 2 + 2)  # each month's heading row (two months) and the dates' second messages

    def test_links_to_the_years_before_and_after_with_messages(self):
        html = self.get(2001, [row('2001-03-01-1')])[0].content.decode()
        self.assertIn('href="/patch/year/1999/" rel="prev"', html)
        self.assertIn('href="/patch/year/2002/" rel="next"', html)
        self.assertIn('<a href="/patch/year/">All years</a>', html)

    def test_first_year_has_no_previous(self):
        html = self.get(1999, [row('1999-03-01-1')])[0].content.decode()
        self.assertNotIn('rel="prev"', html)
        self.assertIn('href="/patch/year/2001/" rel="next"', html)

    def test_a_year_without_messages_is_404(self):
        with self.assertRaises(Http404):
            self.get(2000)


class DateAnchorTests(SimpleTestCase):
    def test_the_day_as_written(self):
        # Stored as written in a UTC field: the anchor is that day, not the day in the site's time zone
        self.assertEqual(listing.date_anchor(datetime.date(1999, 10, 28)), 'd-1999-10-28')
        rows = listing.mark_dates([row('1999-10-28-1')])
        self.assertEqual(rows[0].anchor, 'd-1999-10-28')


@override_settings(SITE_URL=SITE + '/')
class TagPageTests(SimpleTestCase):
    def test_lists_the_tags_messages_by_year(self):
        tag = SimpleNamespace(name='Spells', slug='spells')
        rows = [row('1999-03-01-1'), row('1999-04-01-1'), row('2001-01-05-1')]
        with mock.patch.object(listing, 'get_object_or_404', return_value=tag) as found, \
                mock.patch.object(listing, 'listed_messages') as listed, \
                mock.patch.object(listing, 'message_rows', return_value=rows):
            response = get(listing.topic, '/patch/topic/spells/', 'spells')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(found.call_args.kwargs, {'slug': 'spells'})
        listed.return_value.filter.assert_called_once_with(tags=tag)
        self.assertEqual(view_slugs(html), ['1999-03-01-1', '1999-04-01-1', '2001-01-05-1'])
        self.assertIn('Patch messages on Spells', html)
        self.assertIn('<a href="/patch/year/1999/">1999</a>', html)
        self.assertIn('<a href="/patch/year/2001/">2001</a>', html)
        self.assertNotIn('<tr id=', html)  # date anchors are the year pages'
        self.assertEqual(canonical(html), [SITE + '/patch/topic/spells/'])

    def test_unknown_tag_is_404(self):
        with mock.patch.object(listing, 'get_object_or_404', side_effect=Http404):
            with self.assertRaises(Http404):
                get(listing.topic, '/patch/topic/nope/', 'nope')


@override_settings(SITE_URL=SITE + '/')
class SourcePageTests(SimpleTestCase):
    KEY = 'usenet-alt-games-everquest'

    def get(self, key, profile, rows):
        with mock.patch.object(listing.SourceProfile, 'objects') as profiles, \
                mock.patch.object(listing, 'listed_messages') as listed, \
                mock.patch.object(listing, 'message_rows', return_value=rows):
            profiles.filter.return_value.first.return_value = profile
            response = get(listing.source, f'/patch/source/{key}/', key)
        profiles.filter.assert_called_once_with(key=key)
        return response, listed

    def test_lists_the_messages_credited_to_it_by_its_stored_key(self):
        profile = SimpleNamespace(name='Usenet: alt.games.everquest', key=self.KEY)
        rows = [row('1999-03-01-1', source=profile.name, url=f'/patch/source/{self.KEY}/')]
        response, listed = self.get(self.KEY, profile, rows)
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        listed.return_value.annotate.return_value.filter.assert_called_once_with(
            credited='Usenet: alt.games.everquest')
        self.assertEqual(view_slugs(html), ['1999-03-01-1'])
        self.assertIn('Patch messages credited to Usenet: alt.games.everquest', html)
        self.assertEqual(canonical(html), [f'{SITE}/patch/source/{self.KEY}/'])

    def test_a_renamed_source_keeps_its_address(self):
        profile = SimpleNamespace(name='Usenet newsgroup alt.games.everquest', key=self.KEY)
        response, listed = self.get(self.KEY, profile, [row('1999-03-01-1', source=profile.name)])
        self.assertEqual(response.status_code, 200)
        listed.return_value.annotate.return_value.filter.assert_called_once_with(credited=profile.name)

    def test_unknown_key_is_404(self):
        with self.assertRaises(Http404):
            self.get('nope', None, [])

    def test_a_profile_no_message_credits_is_404(self):
        with self.assertRaises(Http404):
            self.get('angelfire-com', SimpleNamespace(name='angelfire.com', key='angelfire-com'), [])


class TopicsPageTests(SimpleTestCase):
    def test_topics_link_to_their_pages(self):
        with mock.patch.object(views.PatchTag.objects, 'annotate') as annotate, \
                mock.patch.object(views.PatchMessage.objects, 'count', return_value=4):
            annotate.return_value.values_list.return_value = [('spells', 3)]
            html = get(views.topics, '/patch/topics/').content.decode()
        self.assertIn('<a href="/patch/topic/spells/">Spells</a>', html)
        self.assertNotIn('?tag=', html)


def mocked_listings():
    """The sitemap's listings, mocked: two years, one tag, two sources (one with no page) and two messages."""
    messages = mock.MagicMock()
    messages.values_list.return_value = [('1999-04-29-1', None), ('1999-04-29-2', None)]
    return [
        mock.patch.object(sitemaps, 'listed_years', return_value=[{'year': 1999, 'count': 2},
                                                                  {'year': 2000, 'count': 0}]),
        mock.patch.object(sitemaps, 'listed_tags', return_value=[SimpleNamespace(slug='spells')]),
        mock.patch.object(sitemaps, 'listed_sources', return_value=[{'key': 'eqic-net'}, {'key': None}]),
        mock.patch.object(sitemaps, 'listed_messages', return_value=messages),
    ]


EXPECTED_URLS = [SITE + path for path in [
    '/patch/', '/patch/year/', '/patch/topics/', '/patch/coverage/',
    '/patch/year/1999/', '/patch/year/2000/', '/patch/topic/spells/', '/patch/source/eqic-net/',
    '/patch/view/1999-04-29-1', '/patch/view/1999-04-29-2',
]]
# No raw text: each points to its message's page as canonical, and a sitemap lists only canonical addresses
SECTIONS = ['pages', 'years', 'tags', 'sources', 'messages']


@override_settings(SITE_URL=SITE + '/', ALLOWED_HOSTS=['other-host.test'])
class SitemapTests(SimpleTestCase):
    def setUp(self):
        for patcher in mocked_listings():
            patcher.start()
            self.addCleanup(patcher.stop)

    def request(self, path, **params):
        request = RequestFactory().get(path, params, HTTP_HOST='other-host.test')
        request.user = AnonymousUser()
        return request

    def locations(self, response):
        if hasattr(response, 'render'):
            response.render()
        self.assertEqual(response.status_code, 200)
        return re.findall(r'<loc>([^<]+)</loc>', response.content.decode())

    def section(self, url):
        """The addresses in one sitemap file, as /sitemap-<section>.xml[?p=N] gives them."""
        path, _, query = url[len(SITE):].partition('?')
        match = resolve(path)
        self.assertEqual(match.url_name, 'sitemap-section')
        params = dict([query.split('=')]) if query else {}
        return self.locations(match.func(self.request(path, **params), *match.args, **match.kwargs))

    def test_every_page_and_message_from_site_url(self):
        self.assertEqual(sitemaps.sitemap_urls(), EXPECTED_URLS)

    def test_the_index_names_each_sections_file_from_site_url_not_the_requests_host(self):
        response = sitemaps.sitemap_index(self.request('/sitemap.xml'))
        self.assertEqual(self.locations(response), [f'{SITE}/sitemap-{section}.xml' for section in SECTIONS])
        self.assertEqual(response['Content-Type'], 'application/xml')
        self.assertIn('noindex', response['X-Robots-Tag'])

    def test_the_sections_together_are_every_address(self):
        files = sitemaps.sitemap_files()
        self.assertEqual([url for file in files for url in self.section(file)], EXPECTED_URLS)

    def test_a_long_section_is_split_into_pages(self):
        with mock.patch.object(sitemaps.MessagesSitemap, 'limit', 1):
            files = sitemaps.sitemap_files()
            self.assertIn(f'{SITE}/sitemap-messages.xml?p=2', files)
            self.assertEqual([url for file in files for url in self.section(file)], EXPECTED_URLS)

    def test_an_unknown_section_is_404(self):
        from django.contrib.sitemaps.views import sitemap
        with self.assertRaises(Http404):
            sitemap(self.request('/sitemap-nope.xml'), sitemaps=sitemaps.SITEMAPS, section='nope')

    def test_the_sitemaps_addresses(self):
        self.assertEqual(reverse('sitemap'), '/sitemap.xml')
        self.assertEqual(reverse('sitemap-section', kwargs={'section': 'messages'}), '/sitemap-messages.xml')
        self.assertEqual(resolve('/sitemap.xml').func, sitemaps.sitemap_index)

    def test_command_prints_every_url(self):
        out = StringIO()
        call_command('patch_archive_urls', stdout=out)
        self.assertEqual(out.getvalue().splitlines(), EXPECTED_URLS)


class RobotsTests(SimpleTestCase):
    @override_settings(SITE_URL=SITE)
    def test_names_the_sitemap(self):
        lines = robots_txt(RequestFactory().get('/robots.txt')).content.decode().splitlines()
        self.assertIn(f'Sitemap: {SITE}/sitemap.xml', lines)


class IndexRobotsTests(SimpleTestCase):
    """A search or filtered list on /patch/ is not indexed; the front page names its canonical address."""

    def render(self, **context):
        request = RequestFactory().get('/patch/')
        request.user = AnonymousUser()
        html = render_to_string('patch/index.html', context, request=request)
        return html[:html.index('</head>')]

    def test_the_template_marks_a_variant_noindex(self):
        head = self.render(noindex=True, canonical_url=None)
        self.assertIn('<meta name="robots" content="noindex,follow">', head)
        self.assertEqual(canonical(head), [])

    def test_the_template_names_the_canonical_address(self):
        head = self.render(noindex=False, canonical_url=SITE + '/patch/')
        self.assertNotIn('noindex', head)
        self.assertEqual(canonical(head), [SITE + '/patch/'])
