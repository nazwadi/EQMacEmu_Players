import re

from django.test import SimpleTestCase

from patch.search import NO_SOURCE, TRANSLATED, parse_query, source_filter, words_pattern
from patch.views import excerpt, highlight_text


class ParseQueryTests(SimpleTestCase):
    def test_plain_words_are_all_required(self):
        query = parse_query('feign death')
        self.assertEqual(query.required, [['feign'], ['death']])
        self.assertEqual(query.fulltext_query, '+feign +death')

    def test_phrase(self):
        query = parse_query('"Feign Death" bards')
        self.assertEqual(query.required, [['feign', 'death'], ['bards']])
        sql, params = query.sql()
        self.assertEqual(params, ['+feign +death +bards', words_pattern(['feign', 'death'])])
        self.assertIn('REGEXP', sql)

    def test_exclusion(self):
        query = parse_query('feign -death')
        self.assertEqual((query.required, query.excluded), ([['feign']], [['death']]))
        self.assertIn('NOT REGEXP', query.sql()[0])

    def test_plus_is_the_same_as_a_plain_word(self):
        self.assertEqual(parse_query('+feign').required, [['feign']])

    def test_short_words_and_stopwords_use_a_regex(self):
        query = parse_query('AE with mana')
        self.assertEqual(query.fulltext_query, '+mana')
        sql, params = query.sql()
        self.assertEqual(params, ['+mana', words_pattern(['ae']), words_pattern(['with'])])

    def test_word_with_punctuation_is_a_phrase(self):
        self.assertEqual(parse_query("Veeshan's").required, [['veeshan', 's']])

    def test_no_indexed_word_means_no_relevance(self):
        self.assertEqual(parse_query('AE').relevance_sql(), ('0', []))

    def test_nothing_searchable(self):
        self.assertFalse(parse_query('?? "" -'))


class WordsPatternTests(SimpleTestCase):
    """The regex is run by MariaDB; Python's re reads the same syntax, so it is checked here."""

    def match(self, words, text):
        return re.search(words_pattern(words).replace('(?i)', ''), text, re.IGNORECASE) is not None

    def test_whole_words_across_line_breaks(self):
        self.assertTrue(self.match(['feign', 'death'], 'Feign\r\nDeath now works'))
        self.assertFalse(self.match(['ae'], 'maelstrom'))
        self.assertTrue(self.match(['ae'], 'the AE damage'))


class HighlightTests(SimpleTestCase):
    def test_highlights_phrase_and_escapes(self):
        highlighter = re.compile(r'\bfeign[^a-z0-9]+death\b', re.IGNORECASE)
        self.assertEqual(highlight_text('<b> Feign Death', highlighter),
                         '&lt;b&gt; <span class="search-highlight">Feign Death</span>')

    def test_excerpt_around_first_match(self):
        text = 'x ' * 200 + 'Feign Death ' + 'y ' * 200
        self.assertIn('Feign Death', excerpt(text, re.compile('feign', re.IGNORECASE)))


class ExportFilenameTests(SimpleTestCase):
    def test_years_of_the_exported_messages(self):
        from types import SimpleNamespace
        from patch.views import export_filename
        msgs = [SimpleNamespace(patch_year=y) for y in (2004, 1999, 2001)]
        self.assertEqual(export_filename('everquest-patches-feign-death', msgs, 'csv'),
                         'everquest-patches-feign-death-1999-2004.csv')
        self.assertEqual(export_filename('everquest-patches', msgs[:1], 'json'), 'everquest-patches-2004.json')
        self.assertEqual(export_filename('everquest-patches-x', [], 'csv'), 'everquest-patches-x.csv')


class SourceFilterTests(SimpleTestCase):
    def test_special_values(self):
        self.assertEqual(source_filter('none'), NO_SOURCE)
        self.assertEqual(source_filter(' none '), NO_SOURCE)
        self.assertEqual(source_filter('translated'), TRANSLATED)

    def test_empty_means_any_source(self):
        for value in ('', None, '   '):
            self.assertEqual(source_filter(value), '', value)

    def test_any_other_value_is_a_source_name(self):
        self.assertEqual(source_filter(' eqic.net '), 'eqic.net')
        self.assertEqual(source_filter("Dolalin's eq-archives"), "Dolalin's eq-archives")
        self.assertEqual(len(source_filter('x' * 300)), 100)

    def test_export_file_names_say_which_source(self):
        from patch.views import source_file_part
        self.assertEqual(source_file_part(NO_SOURCE), 'no-source')
        self.assertEqual(source_file_part(TRANSLATED), 'translated')
        self.assertEqual(source_file_part("Dolalin's eq-archives"), 'dolalins-eq-archives')
        self.assertEqual(source_file_part(''), '')

    def test_export_file_names_say_which_copy(self):
        from patch.views import copy_file_part
        self.assertEqual(copy_file_part('eqic.net'), 'copy-eqicnet')
        self.assertEqual(copy_file_part("Dolalin's eq-archives"), 'copy-dolalins-eq-archives')
        self.assertEqual(copy_file_part(''), '')

    def test_copy_filter_is_its_own_sql_condition(self):
        from unittest import mock
        from patch import search
        with mock.patch.object(search, 'connection') as connection:
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.fetchall.return_value, cursor.description = [], []
            search.search_patches(start_date='2000-01-01', copy='eqic.net')
            sql, params = cursor.execute.call_args[0]
        self.assertIn('s.position > 0 AND s.name = %s', sql)
        self.assertEqual(sql.count('%s'), len(params))
        self.assertEqual(params[-1], 'eqic.net')
