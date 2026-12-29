"""The formatted view of a patch message keeps underscores, backticks and backslashes as written."""
from django.test import SimpleTestCase

from items.templatetags.markdown_extras import render_markdown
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

    def test_other_markdown_unchanged(self):
        for text in ('*** Hotfix ***\n\n- One\n- Two', '~~struck~~ and **bold**', '# Heading\n\nText at <=50% HP'):
            self.assertEqual(render_patch_markdown(text), render_markdown(text))

    def test_text_with_a_placeholder_is_refused(self):
        with self.assertRaises(ValueError):
            render_patch_markdown('a ' + PLACEHOLDERS['_'] + ' b')
