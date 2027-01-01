"""Fixes for the bugs the December 30, 2026 design review found (docs/design-review/round-1.md)."""
import datetime
import importlib
import inspect
import re
from pathlib import Path

from django.test import SimpleTestCase

from patch.search import FULLTEXT_COLUMNS
from patch.templatetags.patch_dates import written_iso
from patch.views import excerpt, highlight_text

TEMPLATES = Path(__file__).resolve().parent.parent / 'templates' / 'patch'


class SiteSearchColumnsTests(SimpleTestCase):
    def test_the_site_search_uses_the_columns_the_index_covers(self):
        # The full-text index (migration 0043) covers the title and plain text; MATCH on any other column list
        # fails with error 1191, and the navbar search failed for every query
        import common.api
        source = inspect.getsource(common.api)
        self.assertEqual(FULLTEXT_COLUMNS, 'title, body_plaintext')
        self.assertNotIn('body_markdown) AGAINST', source)
        # Since round 2 (B12) it matches as the patch archive's search does, whose MATCH uses those columns
        self.assertIn('parse_query(query)', source)
        self.assertIn('MATCH({FULLTEXT_COLUMNS})', inspect.getsource(importlib.import_module('patch.search')))


class SearchExcerptTests(SimpleTestCase):
    def test_text_with_nothing_to_highlight_is_escaped(self):
        # A search of exclusions only (-word) has no highlighter: the text still goes into the page as text
        self.assertEqual(highlight_text('/petition <msg> command', None), '/petition &lt;msg&gt; command')

    def test_highlighted_text_is_escaped(self):
        html = highlight_text('Use <name> to feign death', re.compile('feign', re.IGNORECASE))
        self.assertIn('&lt;name&gt;', html)
        self.assertIn('<span class="search-highlight">feign</span>', html)

    def test_the_excerpt_starts_close_to_the_match(self):
        text = 'x ' * 200 + 'Feign Death now works' + ' y' * 200
        cut = excerpt(text, re.compile('feign', re.IGNORECASE))
        self.assertLess(cut.index('Feign'), 50)


class WrittenDateTests(SimpleTestCase):
    def test_a_time_is_given_without_a_time_zone(self):
        value = datetime.datetime(1999, 10, 28, 7, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(written_iso(value), '1999-10-28T07:00')

    def test_a_day_only_message_has_no_time(self):
        value = datetime.datetime(1999, 10, 13, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertEqual(written_iso(value), '1999-10-13')

    def test_nothing(self):
        self.assertEqual(written_iso(None), '')


class TemplateTests(SimpleTestCase):
    def read(self, name):
        return (TEMPLATES / name).read_text()

    def test_message_and_index_pages_have_their_own_titles(self):
        self.assertIn('{% block title %}{{ patch_message.search_title }}', self.read('view_patch_message.html'))
        self.assertIn('{% block title %}', self.read('index.html'))

    def test_the_search_form_refines_by_topic_and_source(self):
        form = self.read('includes/search_form.html')
        self.assertIn('<select class="form-select" id="tag" name="tag">', form)
        self.assertIn('<select class="form-select source-select" id="source" name="source">', form)
        self.assertIn('<input type="hidden" name="copy"', form)

    def test_the_source_filter_waits_for_its_button(self):
        index = self.read('includes/search_form.html')
        self.assertNotIn('onchange="this.form.submit()"', index)

    def test_arrow_keys_ignore_modifiers_and_focused_controls(self):
        view = self.read('view_patch_message.html')
        self.assertIn('e.altKey || e.ctrlKey || e.metaKey || e.shiftKey', view)
        self.assertIn('e.target !== document.body', view)

    def test_no_bootstrap_icons(self):
        # Their stylesheet isn't loaded, so they showed as nothing
        for path in TEMPLATES.rglob('*.html'):
            self.assertNotIn('class="bi bi-', path.read_text(), path.name)
