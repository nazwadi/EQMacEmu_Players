from unittest import mock
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, SimpleTestCase

from patch import trends
from patch.search import parse_query
from patch.trends import (MAX_TERM_LENGTH, Term, build_rows, chart, nice_ceiling, read_terms, share,
                          spread_labels, year_counts)


def make_terms(*texts, counts=()):
    terms = [Term(text=t, query=parse_query(t), index=i) for i, t in enumerate(texts)]
    for term, c in zip(terms, counts):
        term.counts = c
    return terms


class ReadTermsTests(SimpleTestCase):
    def test_blanks_and_repeats_are_skipped(self):
        terms, notes = read_terms(['', 'Feign  death', '  ', 'feign death'])
        self.assertEqual([t.text for t in terms], ['Feign death'])
        self.assertEqual(notes, [])

    def test_at_most_three_terms(self):
        terms, notes = read_terms(['a1', 'b1', 'c1', 'd1'])
        self.assertEqual([t.text for t in terms], ['a1', 'b1', 'c1'])
        self.assertEqual([t.index for t in terms], [0, 1, 2])
        self.assertIn('"d1" was left out', notes[0])

    def test_too_long_and_unsearchable_terms_are_noted(self):
        terms, notes = read_terms(['x' * (MAX_TERM_LENGTH + 1), '??', 'lag'])
        self.assertEqual([t.text for t in terms], ['lag'])
        self.assertEqual(len(notes), 2)
        self.assertIn('longer than', notes[0])
        self.assertIn('no letters or numbers', notes[1])

    def test_search_syntax_is_the_index_search(self):
        (term,), _ = read_terms(['"feign death" -bard'])
        self.assertEqual(term.query.required, [['feign', 'death']])
        self.assertEqual(term.query.excluded, [['bard']])

    def test_label_adds_quotes_only_when_there_are_none(self):
        self.assertEqual(Term('lag', parse_query('lag')).label, '“lag”')
        self.assertEqual(Term('"feign death"', parse_query('"feign death"')).label, '"feign death"')


class YearCountsTests(SimpleTestCase):
    def test_uses_the_search_conditions_grouped_by_year(self):
        query = parse_query('"feign death" -bard')
        cursor = mock.MagicMock()
        cursor.fetchall.return_value = [(1999, 3), (2001, 1)]
        with mock.patch.object(trends, 'connection') as connection:
            connection.cursor.return_value.__enter__.return_value = cursor
            self.assertEqual(year_counts(query), {1999: 3, 2001: 1})
        sql, params = cursor.execute.call_args.args
        where_sql, where_params = query.sql()
        self.assertIn(where_sql, sql)
        self.assertIn('GROUP BY patch_year', sql)
        self.assertEqual(params, where_params)


class RowsTests(SimpleTestCase):
    def setUp(self):
        self.terms = make_terms('lag', counts=[{1999: 2}])
        self.rows = build_rows(self.terms, {1999: 10, 2001: 4})

    def test_every_year_from_first_to_last(self):
        self.assertEqual([r['year'] for r in self.rows], [1999, 2000, 2001])

    def test_year_without_messages_is_not_a_year_without_matches(self):
        empty, no_matches = self.rows[1], self.rows[2]
        self.assertTrue(empty['empty'])
        self.assertIsNone(empty['cells'][0]['share'])
        self.assertFalse(no_matches['empty'])
        self.assertEqual(no_matches['cells'][0]['share'], 0)

    def test_share_of_the_year(self):
        self.assertEqual(self.rows[0]['cells'][0]['share'], 20)
        self.assertIsNone(share(0, 0))

    def test_links_search_the_term_in_that_year(self):
        link = urlsplit(self.rows[0]['cells'][0]['link'])
        self.assertEqual(link.path, '/patch/')
        self.assertEqual(parse_qs(link.query), {'q': ['lag'], 'start_date': ['1999-01-01'],
                                                'end_date': ['1999-12-31']})

    def test_no_messages_no_rows(self):
        self.assertEqual(build_rows(self.terms, {}), [])


class AxisTests(SimpleTestCase):
    def test_round_maximums(self):
        self.assertEqual(nice_ceiling(47.4), (50, 10))
        self.assertEqual(nice_ceiling(7), (8, 2))
        self.assertEqual(nice_ceiling(4), (4, 1))
        self.assertEqual(nice_ceiling(0), (1.0, 0.25))

    def test_labels_kept_apart_and_in_bounds(self):
        placed = spread_labels([100, 101, 300], low=20, high=320, gap=16)
        self.assertEqual(placed, [100, 116, 300])
        placed = spread_labels([320, 320, 319], low=20, high=320, gap=16)
        self.assertLessEqual(max(placed), 320)
        ordered = sorted(placed)
        self.assertTrue(all(b - a >= 16 for a, b in zip(ordered, ordered[1:])))


class ChartTests(SimpleTestCase):
    def test_lines_break_at_years_without_messages(self):
        terms = make_terms('lag', 'bazaar', counts=[{1999: 1, 2001: 2, 2002: 1}, {2001: 1}])
        rows = build_rows(terms, {1999: 10, 2001: 10, 2002: 10})
        drawn = chart(terms, rows, 'share')
        lag = drawn['series'][0]
        self.assertEqual(len(lag['paths']), 2)  # 1999, then 2001-2002
        self.assertEqual([m['year'] for m in lag['marks']], [1999, 2001, 2002])
        self.assertEqual([b['year'] for b in drawn['empty_bands']], [2000])
        self.assertIn('end_label', lag)  # two terms: names at the line ends

    def test_zero_matches_sit_on_the_baseline(self):
        terms = make_terms('lag', counts=[{1999: 5}])
        drawn = chart(terms, build_rows(terms, {1999: 10, 2000: 10}), 'share')
        self.assertEqual(drawn['series'][0]['marks'][1]['y'], drawn['base_y'])
        self.assertNotIn('end_label', drawn['series'][0])  # one term: the title names it

    def test_count_axis_uses_whole_messages(self):
        terms = make_terms('lag', counts=[{1999: 5}])
        drawn = chart(terms, build_rows(terms, {1999: 10}), 'count')
        self.assertEqual([t['label'] for t in drawn['ticks']], ['0', '1', '2', '3', '4', '5'])

    def test_mark_label_gives_count_total_and_share(self):
        terms = make_terms('lag', counts=[{1999: 1}])
        drawn = chart(terms, build_rows(terms, {1999: 8}), 'share')
        self.assertEqual(drawn['series'][0]['marks'][0]['label'], 'lag, 1999: 1 of 8 messages (12.5%)')


class TrendsViewTests(SimpleTestCase):
    def get(self, params):
        request = RequestFactory().get('/patch/trends/', params)
        request.user = AnonymousUser()
        with mock.patch.object(trends, 'year_counts', return_value={1999: 2}), \
                mock.patch.object(trends, 'archive_totals', return_value={1999: 10, 2001: 5}):
            return trends.trends(request).content.decode()

    def test_empty_query_explains_with_examples(self):
        html = self.get({})
        self.assertIn('What this shows', html)
        self.assertIn('Examples:', html)
        self.assertNotIn('<svg class="trend-chart"', html)

    def test_chart_table_and_escaping(self):
        html = self.get({'q': ['<b>lag</b>', 'bazaar'], 'show': 'count'})
        self.assertIn('<svg class="trend-chart"', html)
        self.assertIn('The same numbers as a table', html)
        self.assertIn('&lt;b&gt;lag&lt;/b&gt;', html)
        self.assertNotIn('<b>lag</b>', html)
        self.assertIn('Number of messages', html)
        self.assertIn('A year the archive has no messages from', html)  # 2000 has none
