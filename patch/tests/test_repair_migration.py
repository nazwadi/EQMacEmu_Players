import importlib

from django.test import SimpleTestCase

repair = importlib.import_module('patch.migrations.0007_repair_imported_text')

END = '.....................................................................'


class RepairImportedTextTests(SimpleTestCase):
    """Migration 0007: damage left by the first import from the combined archive file."""

    def test_windows_1252_punctuation(self):
        self.assertEqual(repair.repaired('today\x92s \x93news\x94 \x96 EverQuest\x99'), 'today’s “news” – EverQuest™')
        self.assertEqual(repair.repaired('\x81'), '\x81')

    def test_next_file_heading_and_end_rule(self):
        self.assertEqual(repair.repaired('- The EverQuest TeamPatch Messages from January 2008 to June 2008'),
                         '- The EverQuest Team')
        self.assertEqual(repair.repaired('Last line.\n\n' + END + 'Patch Messages from July 2007 to December 2007'),
                         'Last line.')
        self.assertEqual(repair.repaired('Last line.\n ' + END), 'Last line.')

    def test_leaves_clean_text_alone(self):
        text = 'Patch Messages from July 2007 to December 2007 are archived.\n\nA rule:\n' + END + '\nMore.'
        self.assertEqual(repair.repaired(text), text)
