"""common/expansion.py: the server's content rules, as TAKP applies them."""
from unittest import mock

from django.test import RequestFactory, SimpleTestCase, override_settings

from common import expansion
from common.expansion import EXPANSION_ALL, ServerContent


class FakeCursor:
    """Answers the queries _read_server_content makes from a dict of rules, variables, rulesets and flags."""

    def __init__(self, rules, ruleset_variable=None, rulesets=('default',), flags=()):
        self.rules, self.ruleset_variable, self.rulesets, self.flags = rules, ruleset_variable, rulesets, flags
        self.result = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        if 'FROM rule_values' in sql:
            value = self.rules.get(tuple(params))
            self.result = [(value,)] if value is not None else []
        elif 'FROM variables' in sql:
            self.result = [(self.ruleset_variable,)] if self.ruleset_variable else []
        elif 'FROM rule_sets' in sql:
            self.result = [(params[0],)] if params[0] in self.rulesets else []
        elif 'FROM content_flags' in sql:
            self.result = list(self.flags)

    def fetchone(self):
        return self.result[0] if self.result else None

    def fetchall(self):
        return self.result


def read(cursor):
    with mock.patch.object(expansion, 'connections', {'game_database': mock.Mock(cursor=lambda: cursor)}):
        return expansion._read_server_content()


class ReadServerContentTests(SimpleTestCase):
    def test_production_like_rules(self):
        cursor = FakeCursor({('default', 'Expansion:CurrentExpansion'): '3', ('default', 'Character:MaxLevel'): '60'},
                            flags=[('May1999', 1), ('Classic_OldWorldDrops', 0)])
        self.assertEqual(read(cursor), ServerContent(3, 60, ('May1999',), ('Classic_OldWorldDrops',)))

    def test_missing_rules_use_takp_defaults(self):
        self.assertEqual(read(FakeCursor({})), ServerContent(EXPANSION_ALL, 65))

    def test_expansion_out_of_range_means_all(self):
        # SetExpansionContext uses the rule only from Classic (0) to MaxId
        for value in ('-1', '6', '99'):
            content = read(FakeCursor({('default', 'Expansion:CurrentExpansion'): value}))
            self.assertEqual(content.expansion, EXPANSION_ALL, value)

    def test_expansion_from_default_ruleset_level_from_named_ruleset(self):
        cursor = FakeCursor({('default', 'Expansion:CurrentExpansion'): '2', ('pop+', 'Expansion:CurrentExpansion'): '4',
                             ('default', 'Character:MaxLevel'): '65', ('pop+', 'Character:MaxLevel'): '50'},
                            ruleset_variable='pop+', rulesets=('default', 'pop+'))
        self.assertEqual((read(cursor).expansion, read(cursor).max_level), (2, 50))

    def test_unknown_named_ruleset_falls_back_to_default(self):
        cursor = FakeCursor({('default', 'Character:MaxLevel'): '60'}, ruleset_variable='missing')
        self.assertEqual(read(cursor).max_level, 60)

    @override_settings(CURRENT_EXPANSION=1, MAX_PLAYER_LEVEL=55)
    def test_settings_override_the_rules(self):
        cursor = FakeCursor({('default', 'Expansion:CurrentExpansion'): '3', ('default', 'Character:MaxLevel'): '60'})
        self.assertEqual((read(cursor).expansion, read(cursor).max_level), (1, 55))


class FilterSqlTests(SimpleTestCase):
    def test_matches_content_filter_criteria(self):
        sql, params = ServerContent(3, 60, ('May1999', 'Sept2000'), ('Classic_OldWorldDrops',)).filter_sql('ml')
        self.assertEqual(sql, " AND (ml.min_expansion <= %s OR ml.min_expansion = -1)"
                              " AND (ml.max_expansion >= %s OR ml.max_expansion = -1)"
                              " AND ((ml.content_flags IS NULL OR ml.content_flags = '')"
                              " OR CONCAT(',', ml.content_flags, ',') REGEXP %s)"
                              " AND ((ml.content_flags_disabled IS NULL OR ml.content_flags_disabled = '')"
                              " OR CONCAT(',', ml.content_flags_disabled, ',') REGEXP %s)")
        self.assertEqual(params, [3, 3, ',(May1999|Sept2000),', ',(Classic_OldWorldDrops),'])

    def test_all_expansions_compare_with_filter_max_and_no_flags(self):
        sql, params = ServerContent(EXPANSION_ALL, 65).filter_sql('se')
        self.assertEqual(params, [99, 99])
        self.assertNotIn('REGEXP', sql)
        self.assertIn("(se.content_flags IS NULL OR se.content_flags = '')", sql)

    def test_zone_sql(self):
        self.assertEqual(ServerContent(3, 60).zone_sql('z'), (' AND z.expansion <= %s', [3]))
        self.assertEqual(ServerContent(EXPANSION_ALL, 60).zone_sql('z'), ('', []))


class AllowsTests(SimpleTestCase):
    def test_allows(self):
        content = ServerContent(3, 60)
        self.assertEqual([content.allows_expansion(e) for e in (None, 0, 3, 4, 5)], [True, True, True, False, False])
        self.assertEqual([content.allows_level(level) for level in (None, 1, 60, 61, 254)], [True, True, True, False, False])
        self.assertTrue(ServerContent(EXPANSION_ALL, 65).allows_expansion(4))

    def test_restricts(self):
        self.assertFalse(ServerContent(EXPANSION_ALL, 65).restricts)
        self.assertTrue(ServerContent(EXPANSION_ALL, 60).restricts)
        self.assertTrue(ServerContent(4, 65).restricts)
        self.assertEqual(ServerContent(3, 60).expansion_name, 'The Shadows of Luclin')


class VisitorChoiceTests(SimpleTestCase):
    def request(self, cookie=None):
        request = RequestFactory().get('/')
        if cookie is not None:
            request.COOKIES[expansion.EXPANSION_COOKIE] = cookie
        return request

    @mock.patch.object(expansion, 'server_content', return_value=ServerContent(3, 60))
    def test_cookie_and_default(self, _):
        # the archive shows everything unless someone chooses otherwise
        self.assertTrue(expansion.shows_all(self.request()))
        self.assertTrue(expansion.shows_all(self.request('all')))
        self.assertFalse(expansion.shows_all(self.request('current')))
        self.assertTrue(expansion.shows_all(self.request('nonsense')))
        with override_settings(EXPANSION_DEFAULT_VIEW='current'):
            self.assertFalse(expansion.shows_all(self.request()))
            self.assertTrue(expansion.shows_all(self.request('all')))

    def test_content_filter(self):
        luclin = ServerContent(3, 60)
        with mock.patch.object(expansion, 'server_content', return_value=luclin):
            self.assertIsNone(expansion.content_filter(self.request()))
            self.assertEqual(expansion.content_filter(self.request('current')), luclin)
            self.assertIsNone(expansion.content_filter(self.request('all')))
            view = expansion.expansion_view(self.request('all'))
            self.assertTrue(view['showing_all'])
            self.assertEqual(view['content'], luclin)
        with mock.patch.object(expansion, 'server_content', return_value=ServerContent(EXPANSION_ALL, 65)):
            self.assertIsNone(expansion.content_filter(self.request()))
            self.assertIsNone(expansion.content_filter(self.request('current')))  # nothing for the rules to hide
            view = expansion.expansion_view(self.request('current'))
            self.assertTrue(view['showing_all'])
            self.assertIsNone(view['server'])  # no "Server's expansion" option
        with mock.patch.object(expansion, 'server_content', return_value=None):  # game database unreadable
            self.assertIsNone(expansion.content_filter(self.request()))
            self.assertTrue(expansion.expansion_view(self.request())['showing_all'])

    def test_an_era_filters_as_a_server_set_to_it(self):
        flagged = ServerContent(EXPANSION_ALL, 65, ('May1999',), ('Classic_OldWorldDrops',))
        with mock.patch.object(expansion, 'server_content', return_value=flagged):
            content = expansion.content_filter(self.request('era-1'))
            self.assertEqual(content, ServerContent(1, 65, ('May1999',), ('Classic_OldWorldDrops',)))
            self.assertFalse(expansion.shows_all(self.request('era-1')))
            view = expansion.expansion_view(self.request('era-1'))
            self.assertEqual((view['selected'], view['era']), ('era-1', 1))
            self.assertEqual(view['content'].expansion_name, 'The Ruins of Kunark')
        with mock.patch.object(expansion, 'server_content', return_value=None):
            self.assertEqual(expansion.content_filter(self.request('era-0')), ServerContent(0, 65))

    def test_unknown_eras_are_ignored(self):
        for value in ('era-5', 'era-', 'era-x', 'era--1'):
            self.assertIsNone(expansion.chosen_era(self.request(value)), value)


class SwitchTemplateTests(SimpleTestCase):
    """The switch's line: plain while everything shows, marked and explained while a filter hides content."""
    def render(self, cookie=None):
        from django.template.loader import render_to_string
        request = RequestFactory().get('/')
        if cookie is not None:
            request.COOKIES[expansion.EXPANSION_COOKIE] = cookie
        with mock.patch.object(expansion, 'server_content', return_value=ServerContent(3, 60)):
            return render_to_string('includes/expansion_switch.html',
                                    {'expansion_view': expansion.expansion_view(request)})

    def test_everything_by_default(self):
        html = self.render()
        self.assertIn('Showing every expansion in the database.', html)
        self.assertNotIn('expansion-switch-filtered', html)

    def test_a_visitors_filter_is_marked_as_theirs(self):
        html = self.render('current')
        self.assertIn('expansion-switch-filtered', html)
        self.assertIn('Filtered by your setting:', html)
        self.assertIn("showing the server's expansion, The Shadows of Luclin, and earlier, up to level 60.", html)
        self.assertIn('<option value="current" selected>', html)

    def test_an_era(self):
        html = self.render('era-2')
        self.assertIn('expansion-switch-filtered', html)
        self.assertIn('showing The Scars of Velious and earlier.', html)
        self.assertIn('<option value="era-2" selected>Velious</option>', html)

    def test_the_eras_are_offered_on_any_site(self):
        from django.template.loader import render_to_string
        with mock.patch.object(expansion, 'server_content', return_value=ServerContent(EXPANSION_ALL, 65)):
            html = render_to_string('includes/expansion_switch.html',
                                    {'expansion_view': expansion.expansion_view(RequestFactory().get('/'))})
        self.assertIn('value="era-0"', html)
        self.assertNotIn('value="current"', html)

    @override_settings(EXPANSION_DEFAULT_VIEW='current')
    def test_a_sites_default_filter_says_so(self):
        self.assertIn("Filtered by this site's setting:", self.render())

