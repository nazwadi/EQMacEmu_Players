"""
The archive's addresses: the message page's canonical and links, the raw text, the trailing-slash redirect,
/patch/'s robots meta, stored source keys, and the PathRedirect table and middleware.
"""
import datetime
import importlib
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.http import Http404, HttpResponse
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase, override_settings

from patch import views
from patch.admin import PathRedirectAdmin, SourceProfileAdmin
from patch.middleware import PathRedirectMiddleware
from patch.models import PathRedirect, SourceProfile
from patch.utils import source_key

SITE = 'https://archive.example.org'
SLUG = '1999-10-28-1'
migration = importlib.import_module('patch.migrations.0074_source_keys_and_path_redirects')


def message(credited=None):
    return SimpleNamespace(
        slug=SLUG, title='A message', patch_year=1999, patch_number_this_date=1,
        # Stored as written in a UTC field: late in the day, which the site's time zone could read as the next
        patch_date=datetime.datetime(1999, 10, 28, 23, 30, tzinfo=datetime.timezone.utc),
        credited_source=credited, markdown_edited=False, body_plaintext="Line one\nLine two", header="", text_as_written='Line one\nLine two',
        get_absolute_url=lambda: f'/patch/view/{SLUG}', patch_type='patch', collection='patch_history',
        text_url=f'/patch/view/{SLUG}.txt', text_sha256='0' * 64,
        line_notes=SimpleNamespace(all=lambda: []), references_made=SimpleNamespace(all=lambda: []),
        references_received=SimpleNamespace(all=lambda: []),
    )


def request(path='/', **extra):
    req = RequestFactory().get(path, **extra)
    req.user = AnonymousUser()
    return req


@override_settings(SITE_URL=SITE + '/')
class MessagePageTests(SimpleTestCase):
    def context(self, credited=None, keys=None):
        """The context view_patch_message renders the page with, its queries mocked."""
        history = ['quests.models.QuestPatchHistory', 'npcs.models.NPCPatchHistory', 'items.models.ItemPatchHistory',
                   'spells.models.SpellPatchHistory', 'zones.models.ZonePatchHistory']
        patchers = [mock.patch(f'{model}.objects') for model in history] + [
            mock.patch.object(views, 'PatchMessage'), mock.patch.object(views, 'Comment'),
            mock.patch.object(views, 'source_page_keys', return_value=keys or {}),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        views.PatchMessage.objects.filter.return_value.prefetch_related.return_value.first.return_value = \
            message(credited)
        with mock.patch.object(views, 'render', return_value=HttpResponse()) as render:
            views.view_patch_message(request(f'/patch/view/{SLUG}'), SLUG)
        return render.call_args.kwargs['context']

    def test_the_canonical_address_is_from_site_url(self):
        self.assertEqual(self.context()['page_url'], f'{SITE}/patch/view/{SLUG}')
        source = get_template('patch/view_patch_message.html').template.source
        self.assertIn('<link rel="canonical" href="{{ page_url }}">', source)
        self.assertNotIn('request.get_host', source)

    def test_this_date_in_the_timeline(self):
        self.assertEqual(self.context()['timeline_url'], '/patch/year/1999/#d-1999-10-28')
        source = get_template('patch/view_patch_message.html').template.source
        # The date itself links to its day in the timeline (the year page)
        self.assertIn('<a href="{{ timeline_url }}" title="This date in the {{ patch_message.patch_year }} timeline">', source)

    def test_the_credited_sources_page(self):
        credited = SimpleNamespace(name='eqic.net')
        context = self.context(credited, keys={'eqic.net': 'eqic-net'})
        self.assertEqual(context['credited_source_url'], '/patch/source/eqic-net/')
        views.source_page_keys.assert_called_once_with(['eqic.net'])

    def test_a_source_without_a_page_links_to_the_search_filter(self):
        context = self.context(SimpleNamespace(name='A new site'), keys={})
        self.assertEqual(context['credited_source_url'], '/patch/?source=A+new+site')

    def test_no_source(self):
        self.assertIsNone(self.context()['credited_source_url'])

    def test_the_templates_links(self):
        source = get_template('patch/view_patch_message.html').template.source
        self.assertIn('<a href="{% url \'patch:topic\' slug=tag.slug %}">{{ tag.name }}</a>', source)
        self.assertNotIn('?tag=', source)
        self.assertIn('<a href="{{ credited_source_url }}" class="small">All messages credited to', source)
        self.assertNotIn('?source={{', source)
        self.assertEqual(source.count("{% url 'patch:index' %}?source=none"), 2)  # no page for "no source"

    def test_the_download_button_still_downloads(self):
        source = get_template('patch/view_patch_message.html').template.source
        at = source.index("{% url 'patch:raw' slug=patch_message.slug %}")
        self.assertIn('download>', source[at:at + 200])


@override_settings(SITE_URL=SITE + '/')
class RawTextTests(SimpleTestCase):
    def test_shown_inline_with_the_pages_canonical_address(self):
        with mock.patch.object(views, 'PatchMessage') as messages:
            messages.objects.filter.return_value.first.return_value = message()
            response = views.patch_raw(request(f'/patch/view/{SLUG}/raw/'), SLUG)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'], f'inline; filename="{SLUG}.txt"')
        self.assertEqual(response['Link'], f'<{SITE}/patch/view/{SLUG}>; rel="canonical"')
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(response.content.decode(), 'Line one\nLine two')

    def test_an_earlier_address_redirects(self):
        with mock.patch.object(views, 'PatchMessage') as messages, \
                mock.patch.object(views, 'moved_patch', return_value=HttpResponse(status=301)) as moved:
            messages.objects.filter.return_value.first.return_value = None
            views.patch_raw(request('/patch/view/old/raw/'), 'old')
        moved.assert_called_once_with('old', 'patch:raw')


class TrailingSlashTests(SimpleTestCase):
    def setUp(self):
        self.messages = self.enterContext(mock.patch.object(views, 'PatchMessage'))
        self.messages.objects.filter.return_value.exists.return_value = True
        self.moved = self.enterContext(mock.patch.object(views, 'PatchSlugRedirect'))

    def test_redirects_to_the_address_without_it(self):
        response = views.view_with_slash(request(f'/patch/view/{SLUG}/'), SLUG)
        self.assertEqual((response.status_code, response['Location']), (301, f'/patch/view/{SLUG}'))

    def test_keeps_the_query_string(self):
        response = views.view_with_slash(request(f'/patch/view/{SLUG}/?highlight=mana&x=1'), SLUG)
        self.assertEqual(response['Location'], f'/patch/view/{SLUG}?highlight=mana&x=1')

    def test_an_address_with_no_message_is_not_found(self):
        # Round 2 B14: /patch/view/1999-10-28/ gave a permanent redirect to /patch/view/1999-10-28, a 404
        self.messages.objects.filter.return_value.exists.return_value = False
        self.moved.objects.select_related.return_value.filter.return_value.first.return_value = None
        with self.assertRaises(Http404):
            views.view_with_slash(request('/patch/view/1999-10-28/'), '1999-10-28')

    def test_an_old_address_goes_to_the_message_it_became(self):
        self.messages.objects.filter.return_value.exists.return_value = False
        earlier = self.moved.objects.select_related.return_value.filter.return_value.first.return_value
        earlier.patch_message.slug = SLUG
        response = views.view_with_slash(request('/patch/view/old-slug/'), 'old-slug')
        self.assertEqual((response.status_code, response['Location']), (301, f'/patch/view/{SLUG}'))


@override_settings(SITE_URL=SITE + '/')
class IndexViewTests(SimpleTestCase):
    """The browse page's robots meta and canonical address, its queries mocked."""

    def setUp(self):
        patchers = [mock.patch.object(views, name) for name in ('PatchMessage', 'PatchTag', 'PatchSource')] + [
            mock.patch.object(views, 'listed_years', return_value=[]),
            mock.patch.object(views, 'listed_tags', return_value=[]),
            mock.patch.object(views, 'listed_sources', return_value=[
                {'key': 'eqic-net', 'name': 'eqic.net', 'count': 2}, {'key': None, 'name': 'A new site', 'count': 1}]),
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

    def context(self, query=''):
        views.index(request(f'/patch/?{query}'))
        return views.render.call_args.args[2]

    def test_the_plain_page_is_its_own_canonical(self):
        context = self.context()
        self.assertEqual(views.render.call_args.args[1], 'patch/front.html')
        self.assertEqual(context['canonical_url'], SITE + '/patch/')

    def test_other_parameters_keep_the_canonical(self):
        self.assertEqual(self.context('utm_source=feed')['canonical_url'], SITE + '/patch/')

    def test_a_filtered_list_is_not_indexed(self):
        for query in ['source=none', 'copy=eqic.net', 'tag=spells&source=translated', 'scope=context']:
            context = self.context(query)
            self.assertTrue(context['noindex'], query)
            self.assertNotIn('canonical_url', context, query)

    def test_sort_or_page_alone_is_the_front_page(self):
        for query in ['sort=date', 'page=2', 'utm_source=feed']:
            self.context(query)
            self.assertEqual(views.render.call_args.args[1], 'patch/front.html', query)

    def topics(self, *slugs):
        views.PatchTag.objects.order_by.return_value = [SimpleNamespace(slug=slug, name=slug.title()) for slug in slugs]

    def test_a_topic_alone_goes_to_its_page(self):
        self.topics('bug-fixes', 'spells')
        for query, slug in [('tag=spells', 'spells'), ('tag=bugfix', 'bug-fixes'), ('tag=spells&scope=all', 'spells')]:
            response = views.index(request(f'/patch/?{query}'))
            self.assertEqual((response.status_code, response['Location']), (301, f'/patch/topic/{slug}/'), query)

    def test_an_unknown_topic_is_said_so_not_redirected(self):
        # Round 2 B14: ?tag=nonexistent was a permanent redirect to /patch/topic/nonexistent/, a 404
        self.topics('spells')
        response = views.index(request('/patch/?tag=nonexistent'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.context('tag=nonexistent')['unknown_tag'], 'nonexistent')

    def test_blank_words_are_no_search(self):
        # Round 2 B13: a query of spaces listed the whole collection as a search
        self.context('q=+++')
        self.assertEqual(views.render.call_args.args[1], 'patch/front.html')
        views.search_patches.return_value = SimpleNamespace(rows=[], query=None, start_date=None, end_date=None)
        self.assertEqual(self.context('q=+lich+&scope=all')['search_query'], 'lich')

    def test_a_source_alone_goes_to_its_page_if_it_has_one(self):
        with mock.patch.object(views, 'source_page_keys', return_value={'eqic.net': 'eqic-net'}):
            response = views.index(request('/patch/?source=eqic.net'))
        self.assertEqual((response.status_code, response['Location']), (301, '/patch/source/eqic-net/'))
        with mock.patch.object(views, 'source_page_keys', return_value={}):
            self.context('source=A+new+site')
        self.assertEqual(views.render.call_args.args[1], 'patch/index.html')

    def test_a_topic_in_a_search_stays_a_refinement(self):
        self.context('q=lich&tag=bugfix')
        self.assertEqual(views.search_patches.call_args.args[3], 'bug-fixes')  # the old slug is read as the new one

    def test_a_search_is_not_indexed(self):
        context = self.context('q=lag')
        self.assertTrue(context['noindex'])
        self.assertNotIn('canonical_url', context)

    def test_the_browse_block_links_sources_by_key_or_filter(self):
        sources = self.context()['browse_sources']
        self.assertEqual([s['url'] for s in sources], ['/patch/source/eqic-net/', '/patch/?source=A+new+site'])


class SourceKeyTests(SimpleTestCase):
    def test_spaces_colons_dots_and_apostrophes(self):
        self.assertEqual(source_key('Usenet: alt.games.everquest'), 'usenet-alt-games-everquest')
        self.assertEqual(source_key("Dolalin's eq-archives"), 'dolalins-eq-archives')
        self.assertEqual(source_key('EverQuest Beta 3 CD, eqnews.txt'), 'everquest-beta-3-cd-eqnews-txt')
        self.assertEqual(source_key('Daybreak Games forums'), 'daybreak-games-forums')

    def test_a_name_without_letters_still_has_a_key(self):
        self.assertEqual(source_key('???'), 'source')

    def test_the_migration_uses_the_same_rule(self):
        for name in ['Usenet: alt.games.everquest', "Dolalin's eq-archives", 'a/b.c', '???', 'big.or.jp']:
            self.assertEqual(migration.key_for(name), source_key(name), name)


class SourceProfileKeyTests(SimpleTestCase):
    def save(self, profile, taken=(), **kwargs):
        with mock.patch.object(SourceProfile, 'objects') as objects, \
                mock.patch('django.db.models.Model.save') as saved:
            objects.exclude.return_value.values_list.return_value = list(taken)
            profile.save(**kwargs)
        return saved

    def test_a_new_profile_gets_its_key_from_its_name(self):
        profile = SourceProfile(name='Usenet: alt.games.everquest')
        self.save(profile)
        self.assertEqual(profile.key, 'usenet-alt-games-everquest')

    def test_a_key_another_profile_has_gets_a_number(self):
        profile = SourceProfile(name='eqic net')
        self.save(profile, taken=['eqic-net', 'eqic-net-2'])
        self.assertEqual(profile.key, 'eqic-net-3')

    def test_a_key_given_is_kept(self):
        profile = SourceProfile(name='eqic.net', key='chosen-by-hand')
        self.save(profile)
        self.assertEqual(profile.key, 'chosen-by-hand')

    def test_renaming_keeps_the_key(self):
        profile = SourceProfile(pk=4, name='Usenet: alt.games.everquest', key='usenet-alt-games-everquest')
        profile.name = 'Usenet newsgroup alt.games.everquest'
        saved = self.save(profile, update_fields=['name'])
        self.assertEqual(profile.key, 'usenet-alt-games-everquest')
        self.assertEqual(saved.call_args.kwargs['update_fields'], ['name'])

    def test_a_key_made_on_a_partial_save_is_saved(self):
        profile = SourceProfile(pk=4, name='eqic.net', key='')
        saved = self.save(profile, update_fields=['name'])
        self.assertEqual(saved.call_args.kwargs['update_fields'], {'name', 'key'})

    def test_a_long_name_with_a_number_fits(self):
        profile = SourceProfile(name='x' * 100)
        self.save(profile, taken=['x' * 100])
        self.assertEqual(profile.key, 'x' * 98 + '-2')

    def test_the_key_is_read_only_in_the_admin_once_added(self):
        model_admin = SourceProfileAdmin(SourceProfile, admin.site)
        self.assertEqual(model_admin.get_readonly_fields(request(), None), ())
        self.assertEqual(model_admin.get_readonly_fields(request(), SourceProfile(pk=1, name='x', key='x')),
                         ('key',))
        self.assertIn('key', model_admin.list_display)


class StoreKeysMigrationTests(SimpleTestCase):
    """Migration 0074: each existing profile gets the key its name gives; two that would share one stop it."""

    def run_migration(self, names):
        profiles = [mock.Mock(spec=['name', 'key', 'save'], name=name) for name in names]
        for profile, name in zip(profiles, names):
            profile.name = name
        apps = mock.Mock()
        apps.get_model.return_value.objects.order_by.return_value = profiles
        migration.store_keys(apps, None)
        return profiles

    def test_each_profile_gets_its_names_key(self):
        profiles = self.run_migration(['Allakhazam', 'Usenet: alt.games.everquest'])
        self.assertEqual([p.key for p in profiles], ['allakhazam', 'usenet-alt-games-everquest'])
        for profile in profiles:
            profile.save.assert_called_once_with(update_fields=['key'])

    def test_the_field_is_added_without_an_index(self):
        # MariaDB makes an added field's index at the migration's end, beside the unique one; undoing the
        # migration then failed making that index again
        add, _, alter = migration.Migration.operations[:3]
        self.assertFalse(add.field.db_index)
        self.assertTrue(alter.field.unique)

    def test_names_that_share_a_key_stop_it(self):
        with self.assertRaisesRegex(RuntimeError, r'eqic-net: eqic\.net, eqic net'):
            self.run_migration(['eqic.net', 'eqic net', 'Allakhazam'])


class PathRedirectTests(SimpleTestCase):
    def middleware(self, status=404, found=None, path='/patch/old-page/', query=''):
        response = HttpResponse(status=status)
        with mock.patch.object(PathRedirect, 'objects') as objects:
            objects.filter.return_value.first.return_value = found
            result = PathRedirectMiddleware(lambda req: response)(request(f'{path}?{query}' if query else path))
        return result, objects, response

    def test_a_404_for_a_moved_path_redirects_permanently(self):
        result, objects, _ = self.middleware(found=PathRedirect(old_path='/patch/old-page/', new_path='/patch/new/'))
        self.assertEqual((result.status_code, result['Location']), (301, '/patch/new/'))
        objects.filter.assert_called_once_with(old_path='/patch/old-page/')

    def test_a_temporary_move(self):
        moved = PathRedirect(old_path='/patch/old-page/', new_path='/patch/new/', permanent=False)
        result, _, _ = self.middleware(found=moved)
        self.assertEqual((result.status_code, result['Location']), (302, '/patch/new/'))

    def test_keeps_the_query_string_unless_the_new_path_has_one(self):
        moved = PathRedirect(old_path='/patch/old-page/', new_path='/patch/new/')
        self.assertEqual(self.middleware(found=moved, query='a=1')[0]['Location'], '/patch/new/?a=1')
        moved.new_path = '/patch/?tag=spells'
        self.assertEqual(self.middleware(found=moved, query='a=1')[0]['Location'], '/patch/?tag=spells')

    def test_a_path_with_no_new_one_is_gone(self):
        result, _, _ = self.middleware(found=PathRedirect(old_path='/patch/old-page/', new_path=''))
        self.assertEqual(result.status_code, 410)

    def test_a_404_for_a_path_not_listed_stays_a_404(self):
        result, _, response = self.middleware(found=None)
        self.assertIs(result, response)

    def test_other_responses_are_not_looked_up(self):
        for status in (200, 301, 500):
            result, objects, response = self.middleware(status=status, found=PathRedirect(new_path='/x/'))
            self.assertIs(result, response)
            objects.filter.assert_not_called()

    def test_a_database_without_the_table_keeps_the_404(self):
        response = HttpResponse(status=404)
        with mock.patch.object(PathRedirect, 'objects') as objects:
            objects.filter.side_effect = DatabaseError('no such table')
            self.assertIs(PathRedirectMiddleware(lambda req: response)(request('/x/')), response)

    def test_it_is_the_last_middleware(self):
        self.assertEqual(settings.MIDDLEWARE[-1], 'patch.middleware.PathRedirectMiddleware')

    def test_the_paths_are_checked(self):
        for old, new in [('patch/old/', '/new/'), ('/patch/old/?a=1', '/new/'), ('/patch/old/', '/patch/old/')]:
            with self.assertRaises(ValidationError, msg=old):
                PathRedirect(old_path=old, new_path=new).clean()
        PathRedirect(old_path='/patch/old/', new_path='/patch/new/').clean()
        PathRedirect(old_path='/patch/old/', new_path='').clean()

    def test_it_is_in_the_admin(self):
        self.assertIsInstance(admin.site._registry[PathRedirect], PathRedirectAdmin)
