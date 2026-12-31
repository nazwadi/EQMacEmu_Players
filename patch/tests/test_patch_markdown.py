"""The formatted view of a patch message keeps its characters and its structure as written."""
from django.test import SimpleTestCase

from patch.templatetags.patch_markdown import PLACEHOLDERS, render_patch_markdown


class PatchMarkdownTests(SimpleTestCase):
    def test_underscores_in_words(self):
        html = render_patch_markdown('EQUI_BuffWindow.xml\nEQUI_ShortDurationBuffWindow.xml')
        self.assertIn('EQUI_BuffWindow.xml', html)
        self.assertIn('EQUI_ShortDurationBuffWindow.xml', html)
        self.assertNotIn('<em>', html)

    def test_backticks_in_names(self):
        html = render_patch_markdown('- Lord Rak`Ashiir, and Neh`Ashiir will now spawn.')
        self.assertIn('Rak`Ashiir, and Neh`Ashiir', html)
        self.assertNotIn('<code>', html)

    def test_backslashes(self):
        html = render_patch_markdown(r"rename your custom UI's folder (in \EverQuest\uifiles\) to force it")
        self.assertIn(r'(in \EverQuest\uifiles\)', html)

    def test_indented_code_block_keeps_characters(self):
        html = render_patch_markdown('Rangers:\n\n    Kalim`Kar the Gold sells Style_Qmarkbox')
        self.assertIn('<pre><code>Kalim`Kar the Gold sells Style_Qmarkbox', html)

    def test_rule_of_underscores_shows_as_written(self):
        html = render_patch_markdown('May 24, 2024\n_____________________\n\nText')
        self.assertIn('_____________________', html)
        self.assertNotIn('<hr', html)

    def test_markdown_emphasis_and_headings_still_render(self):
        html = render_patch_markdown('# Heading\n\n~~struck~~ and **bold**')
        self.assertIn('<h1', html)
        self.assertIn('<strong>bold</strong>', html)

    def test_line_breaks_are_kept(self):
        html = render_patch_markdown('Rules:\r\nfirst line\r\nsecond line')
        self.assertIn('first line<br />\nsecond line', html)

    def test_a_blank_line_between_bullets_starts_a_new_list(self):
        # October 28, 1999: the "Misses" line is apart from the two clipping-plane rules above it
        html = render_patch_markdown('Rules:\r\n\r\n- Outdoor zones only.\r\n- Fog zones slightly.\r\n\r\n'
                                     '- If the "Misses" chat filter is set to "off"')
        self.assertEqual(html.count('<ul>'), 2)
        self.assertIn('<li>Fog zones slightly.</li>\n</ul>', html)

    def test_a_numbered_list_spaced_out_stays_one_list(self):
        html = render_patch_markdown('Fixes:\n\n1. One\n\n2. Two')
        self.assertEqual(html.count('<ol>'), 1)

    def test_a_wrapped_line_that_starts_with_a_number_stays_text(self):
        for text, kept in (('available in March\n2000. The expansion pack', '2000. The expansion'),
                           ('point limit of\n30. Please spend', '30. Please spend')):
            html = render_patch_markdown(text)
            self.assertIn(kept, html)
            self.assertNotIn('<ol>', html)

    def test_angle_and_square_brackets_show_as_written(self):
        html = render_patch_markdown('/split <plat> <gold> and /dynamiclights [on/off](on by default)')
        self.assertIn('/split &lt;plat> &lt;gold>', html)
        self.assertIn('[on/off](on by default)', html)
        self.assertNotIn('<a ', html)

    def test_text_with_a_placeholder_is_refused(self):
        with self.assertRaises(ValueError):
            render_patch_markdown('a ' + PLACEHOLDERS['_'] + ' b')
