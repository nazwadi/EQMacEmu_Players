"""GAME_SERVER_TOOLS: which game server tools are on, the pages each one owns, and the links hidden while it's off."""
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import get_resolver, resolve

from common import game_server_tools as tools
from EQMacEmu_Players.middleware import GameServerToolsMiddleware

ALL = frozenset(tools.TOOLS)
NONE = frozenset()

# Pages in the accounts and characters apps that are not game server tools: they stay on whatever the setting says.
# A new page in either app must be added here or to tools.URL_TOOLS (test_every_page_is_decided).
SITE_PAGES = {
    'accounts': {'index', 'register', 'login', 'logout', 'list_accounts', 'login_history', 'session_management',
                 'password_change', 'password_change_done', 'mfa_verify', 'mfa_setup', 'mfa_backup_codes',
                 'mfa_disable', 'mfa_passkeys', 'password_reset', 'password_reset_done', 'password_reset_confirm',
                 'password_reset_complete'},
    'characters': {'exp', 'exp_race_id', 'pop_flags'},
    'items': None,  # an archive app: only items:discovered is a tool
}


class ParseTests(SimpleTestCase):
    def test_all_is_the_default(self):
        self.assertEqual(tools.parse(None), ALL)
        self.assertEqual(tools.parse(''), ALL)
        self.assertEqual(tools.parse(' All '), ALL)

    def test_none(self):
        self.assertEqual(tools.parse('none'), NONE)

    def test_a_list(self):
        self.assertEqual(tools.parse(' DKP, raid_scheduler ,'), {'dkp', 'raid_scheduler'})

    def test_unknown_names_stop_startup(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'unknown tool magleo'):
            tools.parse('magleo,dkp')


class UrlOwnershipTests(SimpleTestCase):
    def assertTool(self, path, tool):
        self.assertEqual(tools.tool_for(resolve(path)), tool, path)

    def test_tool_pages(self):
        self.assertTool('/magelo/search/', 'magelo')
        self.assertTool('/character_transfer/', 'character_transfer')
        self.assertTool('/petitions/', 'petitions')
        self.assertTool('/dkp/', 'dkp')
        self.assertTool('/raids/', 'raid_scheduler')
        self.assertTool('/raids/calendar.ics', 'raid_scheduler')
        self.assertTool('/accounts/create', 'accounts')
        self.assertTool('/accounts/server_list', 'accounts')
        self.assertTool('/accounts/convert-to-trader/', 'accounts')
        self.assertTool('/accounts/inventory_search', 'characters')
        self.assertTool('/characters/view/Example', 'characters')
        self.assertTool('/items/discovered', 'discovered_items')

    def test_archive_and_site_account_pages_are_never_tools(self):
        for path in ('/', '/items/search', '/npcs/', '/zones/', '/spells/', '/patch/', '/characters/exp',
                     '/characters/pop-flags', '/accounts/login/', '/accounts/register', '/accounts/list',
                     '/accounts/mfa/passkeys/'):
            self.assertTool(path, None)

    def test_every_page_is_decided(self):
        """Every named page of accounts and characters is either a tool's or a listed site page."""
        resolver = get_resolver()
        for namespace, site_pages in SITE_PAGES.items():
            if site_pages is None:
                continue
            _, sub = resolver.namespace_dict[namespace]
            names = {name for name in sub.reverse_dict if isinstance(name, str)}
            undecided = {name for name in names
                         if (namespace, name) not in tools.URL_TOOLS and name not in site_pages}
            self.assertFalse(undecided, f'{namespace}: decide whether these pages are a game server tool')

    def test_mapped_pages_exist(self):
        resolver = get_resolver()
        for (namespace, name), tool in tools.URL_TOOLS.items():
            self.assertIn(tool, tools.TOOLS)
            _, sub = resolver.namespace_dict[namespace]
            self.assertIn(name, sub.reverse_dict, f'{namespace}:{name}')
        for namespace, tool in tools.APP_TOOLS.items():
            self.assertIn(tool, tools.TOOLS)
            self.assertIn(namespace, resolver.namespace_dict)


class MiddlewareTests(SimpleTestCase):
    def process(self, path):
        request = RequestFactory().get(path)
        request.resolver_match = resolve(path)
        return GameServerToolsMiddleware(lambda r: None).process_view(request, None, (), {})

    @override_settings(GAME_SERVER_TOOLS=frozenset({'dkp'}))
    def test_a_tool_that_is_off_is_404(self):
        with self.assertRaises(Http404):
            self.process('/magelo/search/')
        with self.assertRaises(Http404):
            self.process('/accounts/create')

    @override_settings(GAME_SERVER_TOOLS=frozenset({'dkp'}))
    def test_a_tool_that_is_on_and_the_archive_pass(self):
        self.assertIsNone(self.process('/dkp/'))
        self.assertIsNone(self.process('/items/search'))
        self.assertIsNone(self.process('/accounts/list'))

    @override_settings(GAME_SERVER_TOOLS=NONE)
    def test_none_leaves_the_archive_on(self):
        for path in ('/', '/items/search', '/characters/pop-flags', '/accounts/login/'):
            self.assertIsNone(self.process(path), path)


@override_settings(ALLOWED_HOSTS=['example.org'])
class LinkTests(SimpleTestCase):
    def render(self, template, user=None, context=None):
        request = RequestFactory().get('/', HTTP_HOST='example.org')
        request.user = user or AnonymousUser()
        return render_to_string(template, {'request': request, **(context or {})}, request=request)

    @override_settings(GAME_SERVER_TOOLS=ALL)
    def test_navbar_offers_the_tools(self):
        html = self.render('includes/navbar.html')
        for link in ('/items/discovered', '/magelo/search/', '/dkp/', '/raids/'):
            self.assertIn(f'href="{link}"', html)

    @override_settings(GAME_SERVER_TOOLS=NONE)
    def test_navbar_hides_tools_that_are_off(self):
        user = SimpleNamespace(is_authenticated=True, is_active=True, is_staff=False, username='Tester',
                               email='tester@example.org')
        html = self.render('includes/navbar.html', user=user)
        for link in ('/items/discovered', '/magelo/', '/dkp/', '/raids/', '/petitions/', '/character_transfer/',
                     '/accounts/inventory_search'):
            self.assertNotIn(f'href="{link}', html)
        # the archive and the site account stay, Best in Slot among them
        for link in ('/items/search', '/items/bis', '/characters/exp', '/characters/pop-flags', '/accounts/list',
                     '/accounts/logout/'):
            self.assertIn(f'href="{link}"', html)

    @override_settings(GAME_SERVER_TOOLS=frozenset({'raid_scheduler'}))
    def test_app_strip_shows_only_tools_that_are_on(self):
        html = self.render('includes/sidebar_app_strip.html')
        self.assertIn('href="/raids/"', html)
        self.assertNotIn('/dkp/', html)

    @override_settings(GAME_SERVER_TOOLS=NONE)
    def test_items_sidebar_hides_discovered_items(self):
        self.assertNotIn('/items/discovered', self.render('includes/sidebar_items.html'))

    def test_register_wording_follows_the_accounts_tool(self):
        from accounts.forms import NewUserForm
        with override_settings(GAME_SERVER_TOOLS=ALL):
            self.assertIn('manage your game accounts', self.render('accounts/register.html', context={'form': NewUserForm}))
        with override_settings(GAME_SERVER_TOOLS=NONE):
            html = self.render('accounts/register.html', context={'form': NewUserForm})
            self.assertIn('Create a site account', html)
            self.assertNotIn('game accounts', html)
