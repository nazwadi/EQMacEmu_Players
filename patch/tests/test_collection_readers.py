"""Every reader of the messages, scoped to the right collection: patch history unless it lists both on purpose."""
import csv
import datetime
import io
import json
import re
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from patch import citation, feeds, listing, search, sitemaps, tagging, trends, views
from patch.models import CONTEXT, CONTEXT_TYPES, PATCH_HISTORY, PATCH_HISTORY_TYPES, PATCH_TYPE_CHOICES, PatchMessage
from patch.search import parse_query

UTC = datetime.timezone.utc
SITE = 'https://archive.example.org'


def request(path='/'):
    r = RequestFactory().get(path)
    r.user = AnonymousUser()
    return r


def executed_sql(module, call):
    """The SQL and parameters a raw query in module ran, its cursor mocked."""
    with mock.patch.object(module, 'connection') as connection:
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value, cursor.description = [], []
        call()
        return cursor.execute.call_args[0]


class SearchTests(SimpleTestCase):
    def test_both_collections_unless_asked(self):
        sql, _ = executed_sql(search, lambda: search.search_patches('lich'))
        self.assertNotIn('patch_type IN', sql)

    def test_one_collection(self):
        sql, params = executed_sql(search, lambda: search.search_patches('lich', collection=PATCH_HISTORY))
        self.assertIn("patch_type IN ('patch', 'hotfix', 'change_notice')", sql)
        self.assertEqual(sql.count('%s'), len(params))
        sql, _ = executed_sql(search, lambda: search.search_patches(start_date='2000-01-01', collection=CONTEXT))
        self.assertIn("AND patch_type IN ('developer_post', 'news', 'press_release')", sql)


class TrendsTests(SimpleTestCase):
    def test_matches_and_totals_count_the_same_messages(self):
        sql, _ = executed_sql(trends, lambda: trends.year_counts(parse_query('lich')))
        self.assertIn("patch_type IN ('patch', 'hotfix', 'change_notice')", sql)
        with mock.patch.object(PatchMessage, 'objects') as objects:
            trends.archive_totals()
        objects.in_collection.assert_called_once_with(PATCH_HISTORY)

    def test_the_page_counts_patch_history(self):
        with mock.patch.object(trends, 'year_counts', return_value={1999: 2}) as counts, \
                mock.patch.object(trends, 'archive_totals', return_value={1999: 10}) as totals:
            html = trends.trends(request('/patch/trends/?q=lich')).content.decode()
        self.assertEqual(counts.call_args.args[1], PATCH_HISTORY)
        totals.assert_called_once_with(PATCH_HISTORY)
        self.assertIn("of the archive's 10 patch history messages", html)
        self.assertIn('Counts patch history only', html)


class SiteSearchTests(SimpleTestCase):
    def test_the_sites_search_box_finds_patch_history_only(self):
        from common import api
        with mock.patch.object(api, 'connections') as connections, \
                mock.patch.object(api, 'PatchMessage') as patches:
            for name in ('Items', 'NPCTypes', 'SpellsNew', 'Zone', 'FactionList', 'TradeskillRecipe'):
                self.enterContext(mock.patch.object(api, name))
            cursor = connections['default'].cursor.return_value.__enter__.return_value
            cursor.fetchall.return_value = []
            patches.objects.only.return_value.in_bulk.return_value = {}
            api.api_search(request('/api/search/?q=lich'))
        sql = cursor.execute.call_args[0][0]
        self.assertIn("patch_type IN ('patch', 'hotfix', 'change_notice')", sql)


class HomeTests(SimpleTestCase):
    def test_the_patch_figures_are_patch_history(self):
        from common import home
        with mock.patch.object(home, 'PatchMessage') as patches:
            history = patches.objects.patch_history.return_value
            history.only.return_value = []
            history.values.return_value.annotate.return_value.order_by.return_value = [
                {'patch_year': 1999, 'count': 5}]
            history.count.return_value = 933
            self.assertEqual(home.patch_notes_by_year()['years'][0]['count'], 5)
            self.assertEqual(home.this_week_in_history(datetime.date(2026, 12, 30)), ([], False))
            for name in ('Items', 'NPCTypes', 'SpellsNew', 'Zone', 'Quests', 'TradeskillRecipe', 'FactionList'):
                self.enterContext(mock.patch.object(home, name))
            tile = home.collections({'patch_year__min': 1999, 'patch_year__max': 2008})[0]
        self.assertEqual(tile['count'], 933)
        self.assertIn('change notices', tile['blurb'])
        patches.objects.count.assert_not_called()  # never every message
        patches.objects.only.assert_not_called()


def message(slug, patch_type='patch', **extra):
    day = datetime.date.fromisoformat(slug[:10])
    pm = PatchMessage(slug=slug, title=f'Message {slug}', patch_type=patch_type, body_plaintext='Text',
                      patch_date=datetime.datetime(day.year, day.month, day.day, tzinfo=UTC), patch_year=day.year,
                      **extra)
    return pm


class FeedTests(SimpleTestCase):
    def test_the_patch_feed_is_patch_history(self):
        with mock.patch.object(PatchMessage, 'objects') as objects:
            feeds.LatestPatchesFeed().items()
        objects.patch_history.assert_called_once_with()

    def test_recent_changes_are_those_recorded_latest_first(self):
        qs = feeds.recent_changes()
        sql = str(qs.query)
        self.assertIn('`created_at` IS NOT NULL OR', sql)
        self.assertIn('`text_corrected_at` IS NOT NULL', sql)
        self.assertIn('GREATEST(COALESCE(', sql)
        self.assertEqual([str(o) for o in qs.query.order_by][1], '-id')

    def test_an_added_and_a_corrected_message(self):
        feed = feeds.RecentChangesFeed()
        added = message('2027-01-02-1', created_at=datetime.datetime(2027, 1, 3, 9, tzinfo=UTC))
        added.changed_at = added.created_at
        corrected = message('1999-10-21-1', 'change_notice', text_corrected_at=datetime.datetime(2027, 1, 4, tzinfo=UTC))
        corrected.changed_at = corrected.text_corrected_at
        self.assertEqual(feed.item_title(added), 'Added: Message 2027-01-02-1')
        self.assertEqual(feed.item_title(corrected), 'Corrected: Message 1999-10-21-1')
        self.assertIn('Patch history · Change notice, dated October 21, 1999.', feed.item_description(corrected))
        self.assertEqual(feed.item_pubdate(corrected), corrected.text_corrected_at)
        self.assertEqual(feed.item_guid(corrected), '/patch/view/1999-10-21-1#changed-20270104T000000')
        self.assertFalse(feed.item_guid_is_permalink)

    @override_settings(ALLOWED_HOSTS=['testserver'])
    def test_the_feed_is_served_and_may_be_empty(self):
        from django.urls import resolve
        match = resolve('/patch/feed/changes/')
        self.assertIsInstance(match.func, feeds.RecentChangesFeed)
        with mock.patch.object(feeds, 'recent_changes', return_value=[]):
            response = match.func(request('/patch/feed/changes/'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('recently added or corrected', response.content.decode())


class TaggingTests(SimpleTestCase):
    def test_context_is_never_tagged(self):
        tags = {slug: mock.MagicMock() for slug, _ in tagging.PATCH_TAGS}
        with mock.patch('patch.models.PatchTag.objects') as objects:
            objects.get_or_create.side_effect = lambda slug, defaults: (tags[slug], True)
            news = SimpleNamespace(patch_type='news', body_plaintext='A new spell and a bug fix', tags=mock.MagicMock())
            notice = SimpleNamespace(patch_type='change_notice', body_plaintext='A bug fix', tags=mock.MagicMock())
            self.assertEqual(tagging.autotag([news, notice]), 1)
        news.tags.add.assert_not_called()
        notice.tags.add.assert_called_once_with(tags['bug-fixes'])

    def test_the_command_reads_patch_history(self):
        from django.core.management import call_command
        with mock.patch('patch.management.commands.tag_patches.PatchMessage') as patches, \
                mock.patch('patch.management.commands.tag_patches.autotag', return_value=0), \
                mock.patch('patch.management.commands.tag_patches.transaction'):
            patches.objects.patch_history.return_value.filter.return_value.only.return_value = []
            patches.objects.patch_history.return_value.filter.return_value.count.return_value = 0
            call_command('tag_patches', stdout=io.StringIO())
        patches.objects.filter.assert_not_called()
        self.assertEqual(patches.objects.patch_history.call_count, 2)


def row(slug, patch_type='patch'):
    """A message as message_rows gives it."""
    day = datetime.date.fromisoformat(slug[:10])
    return SimpleNamespace(
        slug=slug, title=f'Message {slug}', patch_year=day.year, patch_type=patch_type,
        patch_date=datetime.datetime(day.year, day.month, day.day, tzinfo=UTC),
        get_patch_type_display=lambda: dict(PATCH_TYPE_CHOICES)[patch_type], credited_name=None, credited_url=None)


@override_settings(SITE_URL=SITE + '/')
class ListingTests(SimpleTestCase):
    def year_page(self, rows, mark=None):
        with mock.patch.object(listing, 'listed_years', return_value=[{'year': 1999, 'count': len(rows)}]), \
                mock.patch.object(listing, 'listed_messages'), \
                mock.patch.object(listing, 'release_mark', return_value=mark), \
                mock.patch.object(listing, 'message_rows', return_value=list(rows)):
            return listing.year(request('/patch/year/1999/'), 1999).content.decode()

    def mark(self):
        return {**listing.RELEASE, 'source': SimpleNamespace(slug='2007-03-14-1', title='March 14, 2007')}

    def test_months_have_headings_with_ids(self):
        html = self.year_page([row('1999-03-01-1'), row('1999-03-20-1'), row('1999-04-02-1')])
        self.assertIn('<h2 id="m-1999-03" class="month-heading">March 1999', html)
        self.assertIn('<h2 id="m-1999-04" class="month-heading">April 1999', html)
        self.assertIn('<a href="#m-1999-04">April</a>', html)  # the page is the year's: the month's name is enough

    def test_the_release_line_sits_above_the_first_message_on_or_after_it(self):
        html = self.year_page([row('1999-03-11-1'), row('1999-03-16-1'), row('1999-03-20-1')], self.mark())
        self.assertEqual(html.count('class="release-mark"'), 1)
        self.assertLess(html.index('Message 1999-03-11-1'), html.index('class="release-mark"'))
        self.assertLess(html.index('class="release-mark"'), html.index('Message 1999-03-16-1'))
        self.assertIn("March 16, 1999: EverQuest's release.", html)
        self.assertIn('Messages above this line are dated before it.', html)
        self.assertIn('On March 16, 2007, EverQuest will celebrate its 8th Anniversary.', html)
        self.assertIn('href="/patch/view/2007-03-14-1"', html)
        self.assertNotIn('beta', html.lower())  # only the dates are known to be before release

    def test_no_release_line_unless_the_release_falls_among_the_rows(self):
        self.assertNotIn('class="release-mark"', self.year_page([row('1999-04-01-1'), row('1999-05-01-1')], self.mark()))
        self.assertNotIn('class="release-mark"', self.year_page([row('1999-03-11-1'), row('1999-03-16-1')]))  # no source

    def test_the_release_mark_needs_its_source_on_the_site(self):
        with mock.patch.object(listing.PatchMessage, 'objects') as objects:
            objects.filter.return_value.only.return_value.first.return_value = None
            self.assertIsNone(listing.release_mark())
            objects.filter.assert_called_once_with(slug='2007-03-14-1')

    def test_one_table_with_both_collections_and_their_counts(self):
        html = self.year_page([row('1999-03-01-1'), row('1999-03-02-1', 'developer_post'),
                               row('1999-03-03-1', 'change_notice'), row('1999-03-04-1', 'news')])
        self.assertEqual(html.count('<table class="listing-table">'), 1)
        self.assertEqual(re.findall(r'href="/patch/view/([^"/]+)"', html),
                         ['1999-03-01-1', '1999-03-02-1', '1999-03-03-1', '1999-03-04-1'])
        self.assertIn('<span class="listing-counts">2 patch history, 2 context</span>', html)
        self.assertEqual(html.count('class="is-context"'), 2)
        self.assertIn('<span class="context-label">Context · Developer post</span>', html)
        self.assertIn('<span class="context-label">Context · News</span>', html)
        self.assertIn('Change notice', html)

    def test_the_hide_context_button_only_hides_rows(self):
        html = self.year_page([row('1999-03-01-1'), row('1999-03-02-1', 'news')])
        self.assertIn('id="toggle-context"', html)
        self.assertIn('hidden>Hide context</button>', html)  # shown by the script, which needs JavaScript
        self.assertIn(".listing-page.hide-context tr.is-context, .listing-page.hide-context .all-context { display: none; }", html)
        self.assertIn("classList.toggle('hide-context'", html)

    def test_no_button_without_context(self):
        html = self.year_page([row('1999-03-01-1'), row('1999-03-02-1', 'hotfix')])
        self.assertIn('2 patch history, 0 context', html)
        self.assertNotIn('id="toggle-context"', html)

    def test_the_years_page_gives_both_counts(self):
        with mock.patch.object(listing, 'listed_years', return_value=[
                {'year': 1999, 'count': 3, 'history': 2, 'context': 1}]), \
                mock.patch.object(listing, 'release_mark', return_value=None):
            html = listing.years(request('/patch/year/')).content.decode()
        self.assertIn('3 messages in all: 2 patch history, 1 context.', html)

    def test_the_listings_still_list_every_message(self):
        self.assertFalse(listing.listed_messages().query.where)


@override_settings(SITE_URL=SITE + '/')
class SitemapTests(SimpleTestCase):
    def urls(self, rows):
        messages = mock.MagicMock()
        messages.values_list.return_value = rows
        with mock.patch.object(sitemaps, 'listed_messages', return_value=messages):
            sitemap = sitemaps.MessagesSitemap()
            urls = sitemap.get_urls(page=1)
        messages.values_list.assert_called_once_with('slug', 'updated_at')
        return urls

    def test_a_context_message_is_in_the_sitemap(self):
        urls = self.urls([('2000-03-14-1', None), ('2000-03-15-1', None)])  # a developer post and a patch
        self.assertIn(f'{SITE}/patch/view/2000-03-14-1', [u['location'] for u in urls])

    def test_lastmod_only_when_recorded(self):
        changed = datetime.datetime(2027, 1, 5, tzinfo=UTC)
        urls = self.urls([('1999-10-21-1', changed), ('1999-10-22-1', None)])
        self.assertEqual([u['lastmod'] for u in urls], [changed, None])


class ExportTests(SimpleTestCase):
    def exported(self, path, found_ids=()):
        with mock.patch.object(views, 'PatchMessage') as patches, \
                mock.patch.object(views, 'search_patches') as searched:
            searched.return_value = SimpleNamespace(rows=[{'id': i} for i in found_ids], query=parse_query(''))
            result = views.exported_messages(request(path))
        return result, patches.objects.in_collection, searched

    def test_by_default_every_message_as_before(self):
        (_, name), in_collection, searched = self.exported('/patch/export/json/')
        in_collection.assert_called_once_with(None)
        self.assertEqual(name, 'everquest-patches')
        searched.assert_not_called()

    def test_one_collection_and_its_file_name(self):
        (_, name), in_collection, _ = self.exported('/patch/export/json/?collection=history')
        in_collection.assert_called_once_with(PATCH_HISTORY)
        self.assertEqual(name, 'everquest-patch-history')
        (_, name), in_collection, _ = self.exported('/patch/export/csv/?collection=context')
        in_collection.assert_called_once_with(CONTEXT)
        self.assertEqual(name, 'everquest-context')
        (_, name), in_collection, _ = self.exported('/patch/export/csv/?collection=nonsense')
        in_collection.assert_called_once_with(None)

    def test_a_filtered_export_searches_the_collection(self):
        (_, name), _, searched = self.exported('/patch/export/csv/?collection=context&tag=spells')
        self.assertEqual(searched.call_args.args[-1], CONTEXT)
        self.assertEqual(name, 'everquest-context-spells')

    def records(self, view, path):
        pm = message('2001-01-14-1', 'developer_post')
        pm.credited_source = None
        pm.other_sources = []
        rows = mock.MagicMock()
        rows.__iter__.return_value = iter([pm])
        rows.aggregate.return_value = {'first': 2001, 'last': 2001}
        with mock.patch.object(views, 'exported_messages', return_value=(rows, 'everquest-patches')), \
                mock.patch.object(PatchMessage, 'tags'), mock.patch.object(PatchMessage, 'date_claims'):
            response = view(request(path))
            body = b''.join(response.streaming_content).decode()
        return response, body

    def test_json_says_the_collection(self):
        _, body = self.records(views.export_json, '/patch/export/json/')
        self.assertEqual(json.loads(body)[0]['collection'], 'context')

    def test_csv_adds_the_collection_at_the_end(self):
        response, body = self.records(views.export_csv, '/patch/export/csv/')
        header, record = list(csv.reader(io.StringIO(body)))
        # New columns go at the end: the collection, then the text's checksum and the address of its bytes
        self.assertEqual(header[-4:], ['url', 'collection', 'text_sha256', 'text_url'])
        self.assertEqual(header[:5], ['title', 'header', 'slug', 'patch_date', 'patch_year'])  # unchanged
        self.assertEqual(record[-3], 'context')


@override_settings(SITE_URL=SITE + '/')
class IndexTests(SimpleTestCase):
    def context(self, query=''):
        patchers = [mock.patch.object(views, name) for name in ('PatchMessage', 'PatchTag', 'PatchSource')] + [
            mock.patch.object(views, 'listed_years', return_value=[]),
            mock.patch.object(views, 'listed_tags', return_value=[]),
            mock.patch.object(views, 'listed_sources', return_value=[]),
            mock.patch.object(views, 'credited_source_counts', return_value=[]),
            mock.patch.object(views, 'date_range', return_value={'first': '', 'last': ''}),
            mock.patch.object(views, 'search_patches'),
            mock.patch.object(views, 'listed_messages'),
            mock.patch.object(views, 'message_rows', return_value=[]),
            mock.patch.object(views, 'render', return_value=HttpResponse()),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        views.search_patches.return_value = SimpleNamespace(start_date='', end_date='', rows=[], query=None)
        views.index(request(f'/patch/?{query}'))
        return views.render.call_args.args[2]

    def test_the_front_page_lists_only_the_latest(self):
        context = self.context()
        self.assertEqual(views.render.call_args.args[1], 'patch/front.html')
        views.PatchMessage.objects.in_collection.assert_not_called()  # no longer every message
        views.listed_messages.return_value.reverse.return_value.values_list.return_value.__getitem__\
            .assert_called_once_with(slice(None, views.LATEST_ON_FRONT_PAGE))
        self.assertEqual(context['scope'], 'history')

    def test_a_filtered_list_is_a_search_of_patch_history_by_default(self):
        context = self.context('source=none')
        # The first search is the list; a second counts the context messages that match too
        self.assertEqual(views.search_patches.call_args_list[0].args[-1], PATCH_HISTORY)
        self.assertEqual(views.search_patches.call_args_list[1].args[-1], CONTEXT)
        views.credited_source_counts.assert_called_once_with(PATCH_HISTORY)
        self.assertEqual(context['scope'], 'history')
        self.assertEqual(context['results_export_query'], 'source=none&collection=history')

    def test_the_other_scopes(self):
        context = self.context('scope=context')
        self.assertEqual(views.search_patches.call_args.args[-1], CONTEXT)
        self.assertTrue(context['noindex'])
        self.assertEqual(context['results_export_query'], 'collection=context')
        self.assertEqual([s['query'] for s in context['scopes']], ['', 'scope=context', 'scope=all'])

    def test_both(self):
        context = self.context('scope=all&source=translated')
        self.assertIsNone(views.search_patches.call_args.args[-1])
        self.assertEqual(context['results_export_query'], 'source=translated')
        self.assertEqual([s['query'] for s in context['scopes']],
                         ['source=translated', 'source=translated&scope=context', 'source=translated&scope=all'])

    def test_search_is_patch_history_by_default(self):
        context = self.context('q=lich')
        self.assertEqual(views.search_patches.call_args_list[0].args[-1], PATCH_HISTORY)
        self.assertEqual(context['results_export_query'], 'q=lich&collection=history')
        context = self.context('q=lich&scope=all')
        self.assertIsNone(views.search_patches.call_args.args[-1])
        self.assertEqual(context['results_export_query'], 'q=lich')

    def test_an_unknown_scope_is_patch_history(self):
        self.assertEqual(views.read_scope('everything'), 'history')
        self.assertEqual(views.read_scope('context'), 'context')

    def test_the_template_has_the_selector_and_the_rule(self):
        from django.template.loader import get_template
        source = get_template('patch/includes/search_form.html').template.source
        self.assertIn('<select class="form-select" id="scope" name="scope"', source)
        # One line, with a link to the whole rule on the coverage page
        self.assertIn('#collections">What counts as which</a>', source)
        self.assertIn('{{ collection_rule }}', get_template('patch/coverage.html').template.source)


class MessagePageTests(SimpleTestCase):
    def context(self, msg):
        patchers = [mock.patch(f'{model}.objects') for model in [
            'quests.models.QuestPatchHistory', 'npcs.models.NPCPatchHistory', 'items.models.ItemPatchHistory',
            'spells.models.SpellPatchHistory', 'zones.models.ZonePatchHistory']] + [
            mock.patch.object(views, 'PatchMessage'), mock.patch.object(views, 'Comment'),
            mock.patch.object(views, 'source_page_keys', return_value={}),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        views.PatchMessage.objects.filter.return_value.prefetch_related.return_value.first.return_value = msg
        with mock.patch.object(views, 'render', return_value=HttpResponse()) as render, \
                mock.patch.object(type(msg), 'line_notes', SimpleNamespace(all=lambda: [])), \
                mock.patch.object(type(msg), 'references_made', SimpleNamespace(all=lambda: [])), \
                mock.patch.object(type(msg), 'references_received', SimpleNamespace(all=lambda: [])):
            views.view_patch_message(request(f'/patch/view/{msg.slug}'), msg.slug)
        return render.call_args.kwargs['context']

    def test_previous_next_and_the_year_are_of_its_own_collection(self):
        msg = message('2001-01-14-1', 'developer_post')
        msg.pk = 1
        with mock.patch.object(PatchMessage, 'credited_source', None, create=True):
            context = self.context(msg)
        views.PatchMessage.objects.in_collection.assert_called_once_with(CONTEXT)
        same = views.PatchMessage.objects.in_collection.return_value
        self.assertEqual(same.filter.call_count, 3)  # next, previous and the year's messages
        self.assertIn('collection_rule', context)

    def test_the_page_says_the_collection_and_type(self):
        source = get_page_source()
        self.assertIn('{{ patch_message.collection_label }} &middot; {{ patch_message.get_patch_type_display }}',
                      source)
        # A link to where the collections are defined, with the definition read out (round 2: no tooltip)
        self.assertIn('<a href="{% url \'patch:coverage\' %}#collections" class="collection-name', source)
        self.assertIn('{{ collection_rule }}</span>', source)
        self.assertIn('Text last corrected', source)
        self.assertIn('{% if patch_message.is_context %}Context{% else %}Patch history{% endif %} in', source)
        self.assertNotIn('posted around', source.lower())


def get_page_source():
    from django.template.loader import get_template
    return get_template('patch/view_patch_message.html').template.source


@override_settings(SITE_URL='https://www.example.com/', SITE_NAME='Example Archive')
class CitationTests(SimpleTestCase):
    accessed = datetime.date(2026, 12, 28)

    def note(self, msg):
        return re.search(r'note +=  ?\{(.*)\},', citation.citations(msg, self.accessed)['bibtex']).group(1)

    def test_a_context_item_is_never_called_a_patch_message(self):
        for patch_type, kind in [('news', 'News'), ('press_release', 'Press release'),
                                 ('developer_post', 'Developer post')]:
            note = self.note(message('2001-01-14-1', patch_type))
            self.assertEqual(note, f'{kind} dated January 14, 2001')
            self.assertNotIn('atch message', citation.citations(message('2001-01-14-1', patch_type),
                                                                 self.accessed)['bibtex'])

    def test_patch_history_types(self):
        self.assertEqual(self.note(message('1999-10-21-1')), 'Patch message dated October 21, 1999')
        self.assertEqual(self.note(message('1999-10-21-1', 'hotfix')), 'Hotfix dated October 21, 1999')
        self.assertEqual(self.note(message('1999-10-21-1', 'change_notice')), 'Change notice dated October 21, 1999')

    @override_settings(TIME_ZONE='America/Los_Angeles')
    def test_the_text_correction_when_recorded(self):
        msg = message('1999-10-21-1', text_corrected_at=datetime.datetime(2027, 1, 5, 18, tzinfo=UTC))
        self.assertEqual(self.note(msg), 'Patch message dated October 21, 1999; text last corrected January 5, 2027')


class CoverageTests(SimpleTestCase):
    def context(self, dated, missing):
        def values_list(*fields, **kwargs):
            if fields == ('patch_date', 'patch_type'):
                return dated
            result = mock.MagicMock()
            result.annotate.return_value = []
            return result

        patchers = [mock.patch.object(views, name) for name in ('PatchSource', 'SourceProfile', 'SourceArtifact')] + [
            mock.patch.object(views, 'PatchMessage'), mock.patch.object(views, 'KnownMissingMessage'),
            mock.patch.object(views, 'listed_years', return_value=[]),
            mock.patch.object(views, 'listed_sources', return_value=[]),
            mock.patch.object(views, 'credited_source_counts', return_value=[]),
            mock.patch.object(views, 'render', return_value=HttpResponse()),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        views.PatchMessage.objects.values_list.side_effect = values_list
        views.PatchSource.objects.filter.return_value.values_list.return_value = []
        views.KnownMissingMessage.objects.all.return_value = missing
        views.coverage(request('/patch/coverage/'))
        return views.render.call_args.args[2]

    def test_months_and_gaps_are_patch_history_and_context_is_counted_apart(self):
        day = lambda s: datetime.datetime.fromisoformat(s).replace(tzinfo=UTC)  # noqa: E731
        dated = [(day('2000-01-01'), 'patch'), (day('2000-03-01'), 'hotfix'), (day('2000-02-01'), 'news'),
                 (day('2000-02-10'), 'developer_post'), (day('2000-02-15'), 'change_notice')]
        missing = [SimpleNamespace(date=datetime.date(2000, 1, 20), collection=PATCH_HISTORY),
                   SimpleNamespace(date=datetime.date(2000, 1, 25), collection=CONTEXT)]
        context = self.context(dated, missing)
        self.assertEqual((context['total'], context['context_total'], context['all_total']), (3, 2, 5))
        (row,) = context['grid']
        self.assertEqual((row['total'], row['context']), (3, 2))
        self.assertEqual([m['count'] for m in row['months'][:3]], [1, 1, 1])  # February: the change notice only
        # The news on February 1 doesn't close the gap from January 1 to February 15
        self.assertEqual([(g['after'].isoformat(), g['before'].isoformat(), g['missing']) for g in context['gaps']],
                         [('2000-01-01', '2000-02-15', 1)])
        self.assertEqual(context['missing'], missing[:1])
        self.assertEqual(context['missing_context'], missing[1:])
