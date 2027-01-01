"""Fixes for the bugs design review round 2 found (docs/design-review.md, section 4.1, B1–B18)."""
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase

from patch import views
from patch.views import results_heading


def source(name):
    return get_template(name).template.source


def css(path):
    return (Path(settings.BASE_DIR) / path).read_text()


class PageFrameTests(SimpleTestCase):
    def test_results_use_the_front_pages_frame(self):
        # B1: the front page was 1000 px wide and the results 1320 px, so the form jumped on a search
        for name in ('patch/index.html', 'patch/front.html'):
            page = source(name)
            self.assertIn("{% include 'patch/includes/listing_style.html' %}", page, name)
            self.assertIn('class="container py-4 listing-page', page, name)


class CoverageTests(SimpleTestCase):
    def test_the_source_tables_links_list_both_collections(self):
        # B4: the counts are of both collections; the links listed patch history only (131 of 132, and so on)
        page = source('patch/coverage.html')
        for link in ('?source=none&amp;scope=all', '?source=translated&amp;scope=all',
                     '?copy={{ row.source_name|urlencode }}&amp;scope=all',
                     '?source={{ row.source_name|urlencode }}&amp;scope=all'):
            self.assertIn(link, page)

    def test_the_caption_says_where_the_month_links_go(self):
        # B18: "links to that month's patch history messages", but they go to the year page, context included
        page = source('patch/coverage.html')
        self.assertNotIn("Each number links to that month's patch history messages", page)
        self.assertIn('lists the month\'s context messages too', page)

    def test_a_context_messages_no_source_link_lists_context(self):
        page = source('patch/view_patch_message.html')
        self.assertEqual(page.count('?source=none{% if patch_message.is_context %}&amp;scope=context{% endif %}'), 2)


class MessagePageTests(SimpleTestCase):
    page = property(lambda self: source('patch/view_patch_message.html'))

    def test_the_current_items_tag_is_dark_on_the_gold(self):
        # B5: #ccc on gold, 1.02:1
        self.assertIn('.list-group-item.active .date-basis {', self.page)

    def test_the_summary_links_are_underlined(self):
        # B6: marked by colour alone
        # Now under the header's one link rule: underlined, with the rest of the header's links
        self.assertIn('.provenance-summary a:not(.badge-patch-type), header .other-dates a {', self.page)
        self.assertIn('text-decoration: underline solid', self.page)

    def test_line_numbers_stay_on_one_row(self):
        # B16: under user text spacing a two-digit number split onto two rows
        self.assertIn('white-space: nowrap;  /* a two-digit number', self.page)

    def test_machine_readable_dates_invent_no_time(self):
        # B10: date:'c' gave T00:00:00 for every message that gives only a day
        self.assertIn('<time datetime="{{ patch.patch_date|written_iso }}"', self.page)
        self.assertNotIn("patch.patch_date|as_written|date:'c'", self.page)

    def test_the_day_isnt_zero_padded(self):
        # B11: "November 03, 1999"
        self.assertIn('date:"F j, Y"', self.page)
        self.assertNotIn('date:"F d, Y"', self.page)

    def test_notes_say_whose_copy_and_are_listed_once(self):
        # B3: "A note on line 14: Lacks the line…" didn't say whose copy; one note on two ranges was listed twice
        self.assertIn("'copy': n.source.name if n.source_id else ''", Path(views.__file__).read_text())
        self.assertIn('function notedLines(range)', self.page)
        self.assertIn("' (about the cop'", self.page)


class ScrollOffsetTests(SimpleTestCase):
    def test_one_offset_for_whatever_is_scrolled_to(self):
        # B8: a focused link could stop under the sticky navbar; the per-element offsets now add only the extra
        self.assertIn('html { scroll-padding-top: calc(var(--navbar-height, 84px) + 0.5rem); }', css('static/css/patch.css'))
        for name in ('patch/includes/listing_style.html', 'patch/view_patch_message.html'):
            self.assertNotIn('scroll-margin-top: calc(var(--navbar-height', source(name), name)

    def test_without_javascript_the_open_menu_is_for_narrow_screens_and_not_sticky(self):
        # B9: the menu was forced open at every width, inside the sticky navbar (336 px of a 320 px phone)
        base = source('base.html')
        self.assertIn('<noscript><style>@media (max-width: 991.98px) { #navbarText { display: block !important; }', base)
        self.assertIn('.navbar { position: static !important; }', base)


class NarrowScreenTests(SimpleTestCase):
    def test_tables_fit_the_narrowest_phones(self):
        # B7: /patch/, /patch/year/ and /patch/topics/ scrolled sideways at 320 px
        self.assertIn('.listing-table.counts-table th, .listing-table.counts-table td { padding: 0.5rem 0.35rem; }',
                      source('patch/includes/listing_style.html'))
        self.assertIn('.topics-table td { overflow-wrap: anywhere; }', source('patch/topics.html'))

    def test_the_results_heading_row_wraps(self):
        # B7 and B17: the row didn't wrap, so it overflowed at 320 px and squeezed the heading into 89 px
        self.assertIn('<div class="results-header mb-3">', source('patch/index.html'))
        self.assertIn('.results-header { display: flex; flex-wrap: wrap;', source('patch/includes/index_style.html'))


class ResultsHeadingTests(SimpleTestCase):
    def test_a_list_with_no_words_says_what_it_is(self):
        # B15: a list filtered by source, copy or topic was headed just "Search results"
        cases = [
            (('', 'history', 'none', '', ''), 'Patch history messages with no source yet'),
            (('', 'all', 'translated', '', ''), 'Messages translated from another language'),
            (('', 'context', 'eqic.net', '', ''), 'Context messages with the earliest copy found at eqic.net'),
            (('', 'all', '', "Dolalin's eq-archives", ''), "Messages with another copy at Dolalin's eq-archives"),
            (('', 'history', '', '', 'Spells'), 'Patch history messages on Spells'),
        ]
        for args, heading in cases:
            self.assertEqual(results_heading(*args), heading)

    def test_words_or_dates_alone_keep_the_search_heading(self):
        self.assertEqual(results_heading('lich', 'history', 'none', '', ''), '')
        self.assertEqual(results_heading('', 'history', '', '', ''), '')


class SearchFormTests(SimpleTestCase):
    def setUp(self):
        for name in ('PatchMessage', 'PatchTag', 'PatchSource'):
            self.enterContext(mock.patch.object(views, name))
        self.enterContext(mock.patch.object(views, 'credited_source_counts', return_value=[]))
        self.enterContext(mock.patch.object(views, 'date_range', return_value={'first': '', 'last': ''}))
        self.render = self.enterContext(mock.patch.object(views, 'render'))
        self.search = self.enterContext(mock.patch.object(views, 'search_patches'))

    def context(self, query):
        views.index(RequestFactory().get(f'/patch/?{query}'))
        return self.render.call_args.args[2]

    def test_a_reversed_range_is_said_so(self):
        # B13: From after To gave a bare "0 found"
        from datetime import datetime
        self.search.return_value = SimpleNamespace(rows=[], query=None, start_date=datetime(2001, 1, 1),
                                                   end_date=datetime(1999, 1, 1))
        self.assertTrue(self.context('start_date=2001-01-01&end_date=1999-01-01')['reversed_range'])
        self.search.return_value = SimpleNamespace(rows=[], query=None, start_date=datetime(1999, 1, 1),
                                                   end_date=datetime(2001, 1, 1))
        self.assertFalse(self.context('start_date=1999-01-01&end_date=2001-01-01')['reversed_range'])


class SiteSearchTests(SimpleTestCase):
    def sql(self, q):
        from common import api
        with mock.patch.object(api, 'connections') as connections, mock.patch.object(api, 'PatchMessage') as patches:
            for name in ('Items', 'NPCTypes', 'SpellsNew', 'Zone', 'FactionList', 'TradeskillRecipe'):
                self.enterContext(mock.patch.object(api, name))
            cursor = connections['default'].cursor.return_value.__enter__.return_value
            cursor.fetchall.return_value = []
            patches.objects.only.return_value.in_bulk.return_value = {}
            api.api_search(RequestFactory().get('/api/search/', {'q': q}))
        return cursor.execute.call_args

    def test_every_word_must_appear_as_in_the_archives_search(self):
        # B12: NATURAL LANGUAGE MODE matched any one word, so "october 28 1999" found 8 wrong messages
        sql, params = self.sql('feign death').args
        self.assertIn('IN BOOLEAN MODE', sql)
        self.assertNotIn('NATURAL LANGUAGE', sql)
        self.assertIn('+feign', params[0])
        self.assertIn('+death', params[0])

    def test_punctuation_alone_searches_nothing(self):
        self.assertIsNone(self.sql('!!!'))
