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


strip = importlib.import_module('patch.migrations.0009_strip_old_import_tails')
RULE = '------------------------------'


class StripOldImportTailsTests(SimpleTestCase):
    """Migration 0009: half-year boundaries left at the end of messages by the import that filled the live site."""

    def test_end_rule_and_next_header_rule(self):
        self.assertEqual(strip.stripped('- The EverQuest Team\r\n\r\n' + END + '\r\n\r\n' + RULE), '- The EverQuest Team')

    def test_file_marker_and_heading(self):
        tail = (f'\n\n{END}\n\n\n{RULE}\n\n{RULE}\n\n{END}\n\n--- FROM FILE: patches-2006-2.txt ---\n\n'
                f'Patch Messages from July 2006 to December 2006\n\n\n{END}\n\n{RULE}')
        self.assertEqual(strip.stripped('address spell interrupts at a later date.' + tail),
                         'address spell interrupts at a later date.')

    def test_leaves_rules_inside_the_text_alone(self):
        text = f'*** Highlights ***\n{RULE}\n- Fixed a bug.\n{END}\nMore.'
        self.assertEqual(strip.stripped(text), text)


times = importlib.import_module('patch.migrations.0011_old_import_times_as_written')


def at(*args):
    from datetime import datetime, timezone
    return datetime(*args, tzinfo=timezone.utc)


class OldImportTimesTests(SimpleTestCase):
    """Migration 0011: the first import stored each time as written plus five hours."""

    def test_reads_the_header_time(self):
        self.assertEqual(times.header_time('1/05/99 8:45pm\r\n ----------------\r\n Sound effects'), (20, 45))
        self.assertEqual(times.header_time('------\r\nApril 14th, Noon\r\n------\r\n1) Fixed.'), (12, 0))
        self.assertIsNone(times.header_time('March 16, 1999\r\n------\r\nWelcome to EverQuest!'))

    def test_evening_message_stored_on_the_next_day(self):
        self.assertTrue(times.stored_late(at(1999, 4, 13, 0, 0), '------\r\nApril 12th, 7:00pm\r\n------\r\nWe will'))

    def test_date_only_header_stored_at_five(self):
        self.assertTrue(times.stored_late(at(1998, 12, 11, 5, 0), 'Several key changes:'))

    def test_rows_already_as_written_are_left_alone(self):
        self.assertFalse(times.stored_late(at(2002, 2, 17, 0, 0), 'February 17, 2002  3:00 am\n- Increased'))
        self.assertFalse(times.stored_late(at(1999, 3, 16, 22, 51, 44), 'March 16, 1999\r\n------\r\nWelcome'))


split = importlib.import_module('patch.migrations.0016_split_january_18_2006_and_number_august_9_2000')


class SplitJanuary18Tests(SimpleTestCase):
    """Migration 0016: the January 18, 2006 row also held the day's follow-up message."""

    def test_cuts_at_the_follow_up_box(self):
        text = (f'- People can no longer make others sit. \n\n\n{END}\n\n{RULE}\n'
                'Follow-Up to the Tradeskill Vendor Error (January 18, 2006):\n' + RULE + '\n\nThis morning we had an error')
        self.assertEqual(split.without_follow_up(text), '- People can no longer make others sit.')

    def test_leaves_other_text_alone(self):
        self.assertEqual(split.without_follow_up('No follow-up here.'), 'No follow-up here.')


punctuation = importlib.import_module('patch.migrations.0017_repair_misdecoded_punctuation')


class MisdecodedPunctuationTests(SimpleTestCase):
    """Migration 0017: punctuation an earlier encoding repair turned into the wrong characters."""

    def test_repairs(self):
        self.assertEqual(punctuation.repaired('Veeshanĺĺs Peak'), 'Veeshan’’s Peak')
        self.assertEqual(punctuation.repaired('set to ľ10'), 'set to –10')
        self.assertEqual(punctuation.repaired('The â€˜;â€™ chat command'), 'The ‘;’ chat command')
        self.assertEqual(punctuation.repaired('If you don㦙 choose'), 'If you don’t choose')

    def test_leaves_clean_text_alone(self):
        self.assertEqual(punctuation.repaired('Don’t – “quoted”'), 'Don’t – “quoted”')
