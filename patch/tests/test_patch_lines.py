"""The plain-text view numbers its lines as the .txt download does, so #L<N> links point at one line."""
import re

from django.template import Context, Template
from django.template.loader import get_template
from django.test import SimpleTestCase

from patch.models import PatchMessage
from patch.templatetags.patch_lines import line_count, numbered_lines, text_lines

LINE = re.compile(r'<span class="pl-line" id="L(\d+)"><a class="pl-num" href="#L(\d+)" data-line="(\d+)"'
                  r' aria-label="Line (\d+)"(?: tabindex="-1")?></a>(.*?)</span>', re.S)


def rendered_lines(html):
    """(number, text) for each line span, checking its id, link and label all give the same number."""
    found = []
    for match in LINE.finditer(html):
        self_number, *others, text = match.groups()
        assert all(other == self_number for other in others), match.group(0)
        found.append((int(self_number), text))
    assert ''.join(m.group(0) for m in LINE.finditer(html)) == html, 'something outside the line spans'
    return found


class TextLinesTests(SimpleTestCase):
    def test_line_endings(self):
        for text in ('one\r\ntwo\r\nthree', 'one\ntwo\nthree', 'one\rtwo\rthree'):
            self.assertEqual(text_lines(text), ['one', 'two', 'three'])

    def test_blank_lines_count(self):
        self.assertEqual(text_lines('one\r\n\r\n\r\nfour'), ['one', '', '', 'four'])

    def test_a_trailing_newline_starts_no_line(self):
        self.assertEqual(text_lines('one\r\ntwo\r\n'), ['one', 'two'])
        self.assertEqual(text_lines('one\n\n'), ['one', ''])

    def test_matches_splitlines_for_the_line_endings_used(self):
        for text in ('a\r\nb\r\n\r\nc\r\n', '\nleading blank', 'x', '\r\n'):
            self.assertEqual(text_lines(text), text.splitlines())

    def test_empty(self):
        self.assertEqual(text_lines(''), [])
        self.assertEqual(text_lines(None), [])
        self.assertEqual(numbered_lines(''), '')


class NumberedLinesTests(SimpleTestCase):
    def test_numbers_follow_the_lines_with_blank_lines(self):
        lines = rendered_lines(numbered_lines('one\r\n\r\nthree\r\n\r\n\r\nsix'))
        self.assertEqual([n for n, _ in lines], [1, 2, 3, 4, 5, 6])
        self.assertEqual([t for _, t in lines], ['one\n', '\n', 'three\n', '\n', '\n', 'six'])

    def test_the_text_inside_is_the_text_as_written(self):
        # With the tags taken out the pre holds the text with LF endings, newline at the end included
        for text in ('one\r\ntwo', 'one\r\ntwo\r\n', 'a\n\nb\n'):
            html = numbered_lines(text)
            self.assertEqual(re.sub(r'<[^>]+>', '', html), text.replace('\r\n', '\n'))
            self.assertEqual(len(rendered_lines(html)), line_count(text))

    def test_text_is_escaped(self):
        html = numbered_lines('<script>alert(1)</script>\r\nFish & Chips "quoted" \'single\'')
        self.assertNotIn('<script>', html)
        self.assertEqual(rendered_lines(html), [
            (1, '&lt;script&gt;alert(1)&lt;/script&gt;\n'),
            (2, 'Fish &amp; Chips &quot;quoted&quot; &#x27;single&#x27;'),
        ])

    def test_ids_are_unique(self):
        html = numbered_lines('\r\n'.join(['same line'] * 120))
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), 120)
        self.assertEqual(len(set(ids)), 120)

    def test_the_anchors_are_in_the_html(self):
        # No script is needed for the ids and links, so a saved copy of the page (Internet Archive) keeps them
        html = numbered_lines('first\r\nsecond')
        self.assertIn('<span class="pl-line" id="L1"><a class="pl-num" href="#L1" data-line="1" aria-label="Line 1">',
                      html)
        self.assertIn('id="L2"><a class="pl-num" href="#L2" data-line="2" aria-label="Line 2" tabindex="-1">', html)

    def test_numbers_are_not_text(self):
        # The numbers are drawn by CSS, so copying the text doesn't copy them
        self.assertEqual(re.sub(r'<[^>]+>', '', numbered_lines('a\nb\nc')), 'a\nb\nc')

    def test_only_the_first_number_is_in_the_tab_order(self):
        html = numbered_lines('a\nb\nc')
        self.assertEqual(html.count('tabindex="-1"'), 2)
        self.assertNotIn('tabindex', html.split('</span>')[0])


class MessageTests(SimpleTestCase):
    def message(self):
        return PatchMessage(header='October 28, 1999', body_plaintext='First change.\r\n\r\nSecond & <third>\r\n')

    def test_lines_are_those_of_the_download(self):
        # The .txt download is text_as_written: the header box, a blank line, then the text
        text = self.message().text_as_written
        lines = rendered_lines(numbered_lines(text))
        self.assertEqual(len(lines), len(text.splitlines()))
        self.assertEqual(lines[1], (2, 'October 28, 1999\n'))
        self.assertEqual(lines[6], (7, 'Second &amp; &lt;third&gt;\n'))

    def test_the_pane_markup(self):
        html = Template('{% load patch_lines %}{% with text=message.text_as_written %}'
                        '<pre id="patch-lines" style="--pl-digits: {{ text|line_count|stringformat:\'d\'|length }}">'
                        '{{ text|numbered_lines }}</pre>{% endwith %}').render(Context({'message': self.message()}))
        self.assertIn('style="--pl-digits: 1"><span class="pl-line" id="L1">', html)
        self.assertEqual(len(re.findall(r'id="L\d+"', html)), 7)
        self.assertNotIn('<third>', html)

    def test_the_message_page_uses_it(self):
        source = get_template('patch/view_patch_message.html').template.source
        self.assertIn('{{ text|numbered_lines:line_marks }}</pre>', source)
        self.assertIn('{% with text=patch_message.text_as_written %}', source)
