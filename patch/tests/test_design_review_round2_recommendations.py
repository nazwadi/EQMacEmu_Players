"""The recommendations from design review round 2 that the owner approved (docs/design-review.md, section 6)."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase

from patch import listing, search, views


def source(name):
    return get_template(name).template.source


def text(path):
    return (Path(settings.BASE_DIR) / path).read_text()


class IndexMocks(SimpleTestCase):
    def setUp(self):
        for name in ('PatchMessage', 'PatchTag', 'PatchSource'):
            self.enterContext(mock.patch.object(views, name))
        self.enterContext(mock.patch.object(views, 'credited_source_counts', return_value=[('b', 1), ('A', 5)]))
        self.enterContext(mock.patch.object(views, 'date_range', return_value={'first': '', 'last': ''}))
        self.enterContext(mock.patch.object(views, 'source_page_keys', return_value={}))
        self.render = self.enterContext(mock.patch.object(views, 'render'))
        self.search = self.enterContext(mock.patch.object(views, 'search_patches'))
        self.search.return_value = SimpleNamespace(rows=[], query=search.parse_query(''), start_date=None, end_date=None)

    def context(self, query):
        views.index(RequestFactory().get(f'/patch/?{query}'))
        return self.render.call_args.args[2]


class SortTests(IndexMocks):
    def test_oldest_first_without_words_newest_first_with_them(self):
        # 1: a list reads in time order, as the year, topic and source pages do
        self.assertEqual(self.context('source=none')['sort'], 'oldest')
        self.assertEqual(self.search.call_args_list[0].args[4], 'oldest')
        self.assertEqual(self.context('q=lich')['sort'], 'date')
        self.assertEqual(self.context('q=lich&sort=oldest')['sort'], 'oldest')
        self.assertTrue(self.context('q=lich&sort=oldest')['sort_explicit'])
        self.assertFalse(self.context('q=lich')['sort_explicit'])

    def test_the_search_orders_oldest_first(self):
        with mock.patch.object(search, 'connection') as connection:
            cursor = connection.cursor.return_value.__enter__.return_value
            cursor.description, cursor.fetchall.return_value = [], []
            search.search_patches('lich', sort='oldest')
        self.assertIn('ORDER BY patch_date ASC, patch_number_this_date ASC', cursor.execute.call_args.args[0])
        self.assertIn('AS source_name', cursor.execute.call_args.args[0])

    def test_the_form_sends_the_order_only_when_picked(self):
        form = source('patch/includes/search_form.html')
        self.assertIn('<option value="oldest"', form)
        self.assertIn('data-default-order="{{ sort }}"', form)
        self.assertIn('sort.disabled = true', form)


class ResultsTests(IndexMocks):
    def test_the_results_are_rendered_once_as_a_list(self):
        # 2: cards and a hidden list doubled every page
        page = source('patch/index.html')
        self.assertEqual(page.count('{% for patch_message in patch_messages %}'), 1)
        self.assertIn('<ol class="result-list" id="search-results">', page)
        # Then the owner's decision 2: Cards dropped, one layout
        self.assertNotIn('as-cards', page)
        self.assertNotIn('data-view="cards"', page)
        self.assertNotIn('search-results-cards', page)

    def test_both_collections_with_nothing_else_points_to_the_year_index(self):
        # 3: it listed all 978 messages on one page
        context = self.context('scope=all')
        self.assertTrue(context['whole_archive'])
        self.search.assert_not_called()

    def test_a_search_of_patch_history_counts_the_context_matches(self):
        # 4: "none found" when the answer was in context
        self.search.side_effect = [
            SimpleNamespace(rows=[], query=search.parse_query('zem'), start_date=None, end_date=None),
            SimpleNamespace(rows=[{'id': 1}], query=search.parse_query('zem'), start_date=None, end_date=None)]
        context = self.context('q=zem')
        self.assertEqual(context['in_context'], 1)
        self.assertIn('scope=all', context['in_context_query'])

    def test_a_date_points_to_its_day(self):
        views.PatchMessage.objects.filter.return_value.exists.return_value = True
        self.search.return_value = SimpleNamespace(rows=[{'id': 1}], query=search.parse_query(''), start_date=None,
                                                   end_date=None)
        day = views.day_asked('1999-10-28')
        self.assertEqual((day['found'], day['url']), (True, '/patch/year/1999/#d-1999-10-28'))
        self.assertIsNone(views.day_asked('1999-13-45'))
        self.assertIsNone(views.day_asked('lich'))

    def test_the_source_menu_has_names_not_counts(self):
        # 5: the counts were of one collection, beside source pages that list both
        self.assertEqual(self.context('q=lich')['credited_sources'], ['A', 'b'])
        self.assertNotIn('({{ count }})', source('patch/includes/search_form.html'))


class MessagePageTests(SimpleTestCase):
    page = property(lambda self: source('patch/view_patch_message.html'))

    def test_the_header_names_other_versions_and_linked_messages(self):
        # 6
        self.assertIn('<a href="#other-versions">Another version</a>', self.page)
        self.assertIn('Referred to by {{ received }} message{{ received|pluralize }}', self.page)
        self.assertIn('id="other-versions"', self.page)

    def test_the_text_is_shown_once_as_published(self):
        # 7, then the owner's decision: the Formatted tab is retired; the plain text has the list of sections
        self.assertNotIn('id="markdown-tab"', self.page)
        self.assertNotIn('role="tablist"', self.page)

    def test_previous_and_next_say_where_they_go(self):
        # 8
        self.assertIn('{{ prev_patch.patch_date|as_written|date:"M j, Y" }}', self.page)
        self.assertIn('aria-label="Next {% if patch_message.is_context %}context{% else %}patch history{% endif %} message', self.page)
        self.assertIn('</i> Patch Archive', self.page)

    def test_line_selection_is_announced_and_leads_to_the_citation(self):
        # 9
        self.assertIn('select(range, true);', self.page)
        self.assertIn("' The citation now links to '", self.page)
        self.assertIn("'Cite ' + (range[0] === range[1] ? 'this line' : 'these lines')", self.page)
        self.assertIn('--pl-gutter: calc(var(--pl-digits, 2) * 1ch + 2rem)', self.page)

    def test_the_page_is_capped_on_wide_screens_and_padded_less_on_phones(self):
        # 10, 11
        self.assertIn('.message-page { max-width: 1400px; margin-inline: auto; }', self.page)
        self.assertIn('.patch-plaintext.pl-lines { padding: 0.5rem !important; }', self.page)

    def test_logging_in_to_correct_returns_to_the_form(self):
        # 12
        self.assertIn("{% url 'patch:correction' slug=patch_message.slug %}", source('patch/includes/correction_form.html'))

    def test_the_collection_label_links_to_the_definition(self):
        # 20: the tooltip closed when the pointer moved onto it, and explained other terms
        self.assertNotIn('data-bs-toggle="tooltip"', self.page)
        self.assertIn('Patch history is patches, hotfixes and change notices; context is news', self.page)

    def test_a_line_link_is_marked_without_javascript_only(self):
        # 25
        self.assertIn('.pl-lines:not(.pl-js) .pl-line:target', self.page)
        self.assertIn("pre.classList.add('pl-js')", self.page)


class ListingTests(SimpleTestCase):
    def test_topic_and_source_pages_get_years_downloads_and_descriptions(self):
        # 13, 14, 15
        rows = [SimpleNamespace(patch_year=2000), SimpleNamespace(patch_year=1999), SimpleNamespace(patch_year=2000)]
        with mock.patch.object(listing, 'render') as render, \
                mock.patch.object(listing, 'collection_counts', return_value={}):
            listing.listing_page(RequestFactory().get('/'), {'patch_messages': rows, 'export_filter': {'tag': 'spells'}})
        context = render.call_args.args[2]
        self.assertEqual((context['listed_years'], context['export_query']), ([1999, 2000], 'tag=spells'))
        page = source('patch/listing.html')
        self.assertIn('{{ profile.description }}', page)
        self.assertIn('<nav class="month-jump small mb-3" aria-label="Years">', page)
        self.assertIn("{% url 'patch:export_csv' %}?{{ export_query }}", page)

    def test_hide_context_says_what_it_did(self):
        # 16
        page = source('patch/listing.html')
        self.assertIn("button.textContent = hide ? 'Show context' : 'Hide context';", page)
        self.assertIn("table.classList.add('all-context')", page)
        self.assertIn('id="context-status" role="status"', page)

    def test_count_headers_sit_over_their_numbers(self):
        # 17
        self.assertIn('.listing-table td.count, .listing-table th.count { text-align: right; }',
                      source('patch/includes/listing_style.html'))

    def test_the_front_page_doesnt_repeat_the_definition(self):
        # 18
        self.assertNotIn('(patches, hotfixes and change notices) with the context kept beside it', source('patch/front.html'))


class AccessibilityTests(SimpleTestCase):
    def test_slash_opens_search_only_when_nothing_has_focus(self):
        # 19 (WCAG 2.1.4)
        js = text('static/js/search.js')
        self.assertIn("const nothingFocused = e.target === document.body", js)
        self.assertNotIn("e.key === '/' && !['INPUT', 'TEXTAREA'].includes(e.target.tagName)", js)

    def test_the_home_page_lists_the_years_as_links(self):
        # 21 (WCAG 2.5.8)
        self.assertIn('<nav class="home-year-links"', source('accounts/index.html'))

    def test_the_coverage_focus_ring_has_two_tones(self):
        # 22 (WCAG 1.4.11)
        self.assertIn('outline: 2px solid #000; outline-offset: -2px; box-shadow: inset 0 0 0 4px #fff;',
                      source('patch/coverage.html'))


class SmallFixTests(SimpleTestCase):
    def test_the_site_search_says_more_only_at_its_limit(self):
        # 23
        js = text('static/js/search.js')
        self.assertIn('results.patches.length >= PATCH_RESULTS_LIMIT', js)
        self.assertNotIn('More Patch History (${results.patches.length}+)\n            </a>', js)

    def test_no_source_doesnt_claim_a_first_publication(self):
        # 24
        for name in ('patch/view_patch_message.html', 'patch/coverage.html'):
            self.assertNotIn("first published hasn't", source(name), name)
        self.assertIn('<dt>Earliest copy found:</dt>', source('patch/compare.html'))

    def test_popper_loads_once(self):
        # 26: the Bootstrap bundle carried a second copy
        base = source('base.html')
        self.assertNotIn('bootstrap.bundle', base)
        self.assertEqual(base.count('popper.min.js'), 1)
