import tempfile
from datetime import datetime, timezone
from pathlib import Path

from django.template import Context, Template
from django.test import SimpleTestCase, override_settings

from patch.management.commands.import_patches import (
    KnownMessage, decode_line, find_match, get_expansion, parse_file, parse_header, same_day, text_key,
)

RULE = b'------------------------------'
END = b'.....................................................................'


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


class ArchiveFileTests(SimpleTestCase):
    """Reading the patcheq archive's half-year files (patches-YYYY[-N].txt)."""

    def parse(self, name, *lines):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / name
            path.write_bytes(b'\r\n'.join(lines))
            return parse_file(path)

    def test_decodes_each_line_on_its_own(self):
        self.assertEqual(decode_line('today’s'.encode('utf-8')), 'today’s')
        self.assertEqual(decode_line(b'today\x92s'), 'today’s')  # Windows-1252
        self.assertEqual(decode_line(b'\x81'), '\x81')  # undefined in Windows-1252: kept as Latin-1

    def test_reads_messages_between_rules(self):
        messages = self.parse(
            'patches-2004-1.txt',
            b'Patch Messages from January 2004 to June 2004', b'', END, b'',
            RULE, b'March 3, 2004', RULE, b'', b'Section one', RULE, b'- inside the message', b'', END, b'',
            RULE, b'March 9, 2004  3:00 am', RULE, b'', b'Second message \x96 with a dash', b'', b' ' + END, b'',
        )
        self.assertEqual([m.title for m in messages], ['March 3, 2004', 'March 9, 2004  3:00 am'])
        self.assertEqual(messages[0].body, 'Section one\n' + RULE.decode() + '\n- inside the message')
        self.assertEqual(messages[1].body, 'Second message – with a dash')  # an indented end rule still ends it
        self.assertEqual(messages[1].patch_date, utc(2004, 3, 9, 3, 0))

    def test_source_line_in_the_body_or_the_header_box(self):
        messages = self.parse(
            'patches-2015-1.txt',
            RULE, b'Hotfix Notes: January 8, 2015', RULE, b'Source: https://example.com/a', b'', b'*** Hotfix ***', END,
            RULE, b'Game Update Notes: January 20, 2016', b'Source: https://example.com/b', RULE, b'', b'Notes', END,
        )
        self.assertEqual([(m.source_url, m.body) for m in messages],
                         [('https://example.com/a', '*** Hotfix ***'), ('https://example.com/b', 'Notes')])

    def test_year_from_the_file_name_when_the_header_has_none(self):
        self.assertEqual(parse_header('April 14th, Noon', 1999), ('April 14, 1999  Noon', utc(1999, 4, 14, 12, 0)))
        self.assertEqual(parse_header('January 28th, 7:00pm Emergency Patch', 2000),
                         ('January 28, 2000  7:00pm Emergency Patch', utc(2000, 1, 28, 19, 0)))
        self.assertEqual(parse_header('May 3rd, 5:00pm', 1999)[0], 'May 3, 1999  5:00pm')

    def test_headers_with_a_year_keep_their_wording(self):
        self.assertEqual(parse_header('Hotfix for November 20, 2010', None), ('Hotfix for November 20, 2010', utc(2010, 11, 20)))
        # The title writes the date one way; ArchiveMessage.header keeps the line as written
        self.assertEqual(parse_header('April 28th, 1999', 2005), ('April 28, 1999', utc(1999, 4, 28)))
        self.assertEqual(parse_header('Hotfix Notes: May 03, 2019', None)[0], 'Hotfix Notes: May 3, 2019')
        self.assertEqual(parse_header('December 8, 1999  12:30 am', None)[1], utc(1999, 12, 8, 0, 30))
        self.assertEqual(parse_header('Patch notes', 1999), ('Patch notes', None))

    def test_expansion_by_release_date(self):
        self.assertEqual(get_expansion(utc(1999, 3, 1)), 'beta')  # before launch on March 16, 1999
        self.assertEqual(get_expansion(utc(2010, 10, 11)), 'underfoot')
        self.assertEqual(get_expansion(utc(2010, 10, 12)), 'hot')
        self.assertEqual(get_expansion(utc(2011, 11, 15)), 'voa')
        self.assertEqual(get_expansion(utc(2003, 2, 23)), 'pop')
        self.assertEqual(get_expansion(utc(2003, 2, 24)), 'ykesha')
        self.assertEqual(get_expansion(utc(2020, 12, 8)), 'cov')
        self.assertEqual(get_expansion(utc(2022, 1, 19)), 'tol')
        self.assertEqual(get_expansion(utc(2022, 12, 5)), 'tol')
        self.assertEqual(get_expansion(utc(2022, 12, 6)), 'nos')
        self.assertEqual(get_expansion(utc(2023, 12, 5)), 'ls')
        self.assertEqual(get_expansion(utc(2024, 12, 3)), 'tob')
        self.assertEqual(get_expansion(utc(2025, 12, 2)), 'sor')
        self.assertEqual(get_expansion(utc(2026, 12, 1)), 'sor')


class MatchingTests(SimpleTestCase):
    """Recognising messages that are already on the site."""
    opening = 'The following changes have been implemented with the latest patch. ' * 4

    def known(self, text, *date):
        return KnownMessage('On the site', utc(*date), text_key(text))

    def test_same_text_despite_punctuation_and_wrapping(self):
        site = self.known(self.opening + "Corpses can't be resurrected.", 1999, 9, 28)
        kind, match = find_match(text_key(self.opening.replace('. ', '.\n') + 'Corpses can’t be resurrected.'),
                                 utc(1999, 9, 28), [site])
        self.assertEqual((kind, match), ('same', site))

    def test_same_text_after_a_header_line(self):
        # An earlier import kept each message's header line at the start of its body.
        site = self.known('1/05/99 12:30pm\r\n ----------------\r\n ' + self.opening, 1999, 1, 5)
        self.assertEqual(find_match(text_key(self.opening), utc(1999, 1, 5), [site]), ('same', site))

    def test_more_than_a_header_line_in_front_is_not_the_same(self):
        site = self.known('An earlier message on the same day, far too long to be only a header line. ' * 2 + self.opening, 2001, 1, 1)
        self.assertEqual(find_match(text_key(self.opening), utc(2001, 1, 1), [site])[0], 'revised')

    def test_short_text_must_match_exactly_even_after_a_header(self):
        site = self.known('January 1, 2001  Servers are down.', 2001, 1, 1)
        self.assertEqual(find_match(text_key('Servers are down.'), utc(2001, 1, 1), [site]), (None, None))

    def test_revised_text(self):
        site = self.known(self.opening + 'Short version.', 1999, 4, 29)
        kind, _ = find_match(text_key('Hello All, I waited until tonight. ' + self.opening + 'Longer version.'),
                             utc(1999, 4, 27), [site])
        self.assertEqual(kind, 'revised')

    def test_shared_opening_alone_is_not_a_revision(self):
        # Weekly patches can open with the same running announcement.
        site = self.known(self.opening + 'Fixed the bank. ' * 40, 2007, 3, 29)
        self.assertEqual(find_match(text_key(self.opening + 'New spells for every class. ' * 40), utc(2007, 4, 5), [site]),
                         (None, None))

    def test_only_compares_messages_within_a_month(self):
        site = self.known(self.opening, 2001, 1, 1)
        self.assertEqual(find_match(text_key(self.opening), utc(2001, 3, 1), [site]), (None, None))

    def test_short_messages_must_match_exactly(self):
        site = self.known('Servers are down.', 2001, 1, 1)
        self.assertEqual(find_match(text_key('Servers are down. Back soon.'), utc(2001, 1, 1), [site]), (None, None))


class SameDayTests(SimpleTestCase):
    """The archive's dates against dates on the site, which an earlier import stored converted to UTC."""

    def test_same_utc_day(self):
        self.assertTrue(same_day(utc(1999, 4, 12, 19), utc(1999, 4, 12, 19)))

    @override_settings(TIME_ZONE='America/New_York')
    def test_evening_message_stored_as_next_utc_day(self):
        # 7:00pm read as Eastern time is midnight UTC the next day.
        self.assertTrue(same_day(utc(1999, 4, 13), utc(1999, 4, 12, 19)))

    @override_settings(TIME_ZONE='America/New_York')
    def test_different_day(self):
        self.assertFalse(same_day(utc(1999, 4, 29, 12), utc(1999, 4, 27, 12)))


class SourceNotesTests(SimpleTestCase):
    """The patch page links a source URL exactly as archived (urlize would re-encode "?threads/")."""
    template = Template(
        '{% if notes|slice:":4" == "http" %}<a href="{{ notes }}">{{ notes }}</a>{% else %}{{ notes }}{% endif %}'
    )

    def test_source_url_is_linked_unchanged(self):
        url = 'https://example.com/eq/index.php?threads/game-update-notes.1/'
        self.assertIn(f'href="{url}"', self.template.render(Context({'notes': url})))

    def test_other_notes_are_text(self):
        self.assertEqual(self.template.render(Context({'notes': 'EverQuest live patch archive'})), 'EverQuest live patch archive')
