"""Migration 0020 (one form for every patch message) and the rules the importer shares with it."""
import datetime
import importlib

from django.test import SimpleTestCase

from patch.utils import date_slug, title_from_header

migration = importlib.import_module('patch.migrations.0020_consistent_headers_titles_and_date_slugs')
UTC = datetime.timezone.utc
OLD = 'Combined EverQuest live server patch archive, 1999–2010'

SAMPLE_HEADERS = [
    ('7/7/98 4:18PM', '1998-07-07'), ('99/2/10 10:41am', '1999-02-10'), ('April 14th, Noon', '1999-04-14'),
    ('Dcember 3, 2001', '2001-12-03'), ('April 28th, 1999', '1999-04-28'), ('April 27, 1999', '1999-04-29'),
    ('Server Update 6/13/99 3:30 pm', '1999-06-13'), ('January 28th, 7:00pm Emergency Patch', '2000-01-28'),
    ('Follow-Up to the Tradeskill Vendor Error (January 18, 2006):', '2006-01-18'),
    ('Game Update Notes: January 4, 2018 (rescheduled to January 5, 2018)', '2018-01-04'),
    ('Hotfix Notes: December 1st, 2016', '2016-12-01'), ('', '1998-12-01'), ('Patch notes', '2003-05-01'),
]


def message(id, title, body, when, number=1, slug=None, source=OLD, header='', patch_type='patch'):
    return {'id': id, 'title': title, 'slug': slug or f'old-{id}', 'header': header, 'body_plaintext': body,
            'body_markdown': body, 'markdown_edited': False, 'patch_date': when, 'patch_number_this_date': number,
            'patch_type': patch_type, 'source_notes': source}


class TitleTests(SimpleTestCase):
    def test_examples(self):
        day = datetime.date.fromisoformat
        self.assertEqual(title_from_header('7/7/98 4:18PM', day('1998-07-07')), 'July 7, 1998 4:18PM')
        self.assertEqual(title_from_header('April 14th, Noon', day('1999-04-14')), 'April 14, 1999  Noon')
        self.assertEqual(title_from_header('Dcember 3, 2001', day('2001-12-03')), 'December 3, 2001')
        self.assertEqual(title_from_header('99/2/10 10:41am', day('1999-02-10')), 'February 10, 1999 10:41am')
        # The stored date wins: this message was re-dated from its header's April 27
        self.assertEqual(title_from_header('April 27, 1999', day('1999-04-29')), 'April 29, 1999')
        self.assertEqual(title_from_header('', day('1998-12-01')), 'December 1, 1998')

    def test_importer_and_migration_agree(self):
        for header, day in SAMPLE_HEADERS:
            day = datetime.date.fromisoformat(day)
            self.assertEqual(title_from_header(header, day), migration.title_for(header, day), header)

    def test_date_slug(self):
        self.assertEqual(date_slug(datetime.date(1999, 4, 29), 2), '1999-04-29-2')


class SplitHeaderTests(SimpleTestCase):
    def test_boxed(self):
        text = '------------------------------\r\nApril 27, 1999\r\n------------------------------\r\n\r\nHello All,\r\n'
        self.assertEqual(migration.split_header(text), ('April 27, 1999', 'Hello All,\r\n'))

    def test_header_then_rule(self):
        text = 'July 14, 2004\r\n------------------------------\r\n\r\nHeadlines!\r\n'
        self.assertEqual(migration.split_header(text), ('July 14, 2004', 'Headlines!\r\n'))

    def test_beta_header_with_indented_rule(self):
        text = '1/05/99 12:30pm\r\n ----------------\r\n The follow changes\r\n'
        self.assertEqual(migration.split_header(text), ('1/05/99 12:30pm', ' The follow changes\r\n'))

    def test_date_only_line(self):
        self.assertEqual(migration.split_header('1/11/99 8pm\r\n The new sound engine\r\n'),
                         ('1/11/99 8pm', ' The new sound engine\r\n'))

    def test_no_header(self):
        for text in ('The latest patch resolves an issue.\r\n', 'A character has reached level 50, on 2/1/99.\r\n\r\nMore'):
            self.assertEqual(migration.split_header(text), ('', text))

    def test_markdown_heading(self):
        self.assertEqual(migration.split_markdown_header('### April 12th, 7:00pm\r\n\r\nWe will', 'April 12th, 7:00pm'),
                         'We will')
        self.assertIsNone(migration.split_markdown_header('### News Bit\r\n\r\nMusic', 'April 6, 1999'))


class PlanTests(SimpleTestCase):
    def test_one_form(self):
        rows = [
            message(1, '1999 04 06 1', 'April 6, 1999\r\n----------\r\n\r\nFirst', datetime.datetime(1999, 4, 6, tzinfo=UTC), 1, '1999-04-06-1'),
            message(2, '1999 04 06 2', 'April 6, 1999\r\n----------\r\n\r\nSecond', datetime.datetime(1999, 4, 6, tzinfo=UTC), 2, '1999-04-06-2'),
            message(3, 'Hotfix Notes: May 03, 2019', 'Text', datetime.datetime(2019, 5, 3, tzinfo=UTC), 1,
                    'hotfix-notes-may-03-2019', source='https://forums.example.com/1'),
        ]
        plan = migration.plan(rows)
        self.assertEqual(plan[1], {'header': 'April 6, 1999', 'body_plaintext': 'First', 'body_markdown': 'First',
                                   'title': 'April 6, 1999'})
        self.assertEqual(plan[2]['title'], 'April 6, 1999 (2)')
        self.assertNotIn('slug', plan[2])
        self.assertEqual(plan[3], {'header': 'Hotfix Notes: May 03, 2019', 'title': 'Hotfix Notes: May 3, 2019',
                                   'patch_type': 'hotfix', 'slug': '2019-05-03-1'})

    def test_numbers_follow_time(self):
        rows = [
            message(1, 'A', 'x', datetime.datetime(2001, 9, 11, 3, tzinfo=UTC), 1, '2001-09-11-1-1'),
            message(2, 'B', 'y', datetime.datetime(2001, 9, 11, 0, tzinfo=UTC), 2, '2001-09-11-1'),
        ]
        plan = migration.plan(rows)
        self.assertEqual((plan[2].get('slug'), plan[2]['patch_number_this_date']), (None, 1))
        self.assertEqual((plan[1]['slug'], plan[1]['patch_number_this_date']), ('2001-09-11-2', 2))

    def test_refuses_to_move_an_address(self):
        rows = [
            message(1, 'A', 'x', datetime.datetime(2001, 9, 11, 0, tzinfo=UTC), 1, '2001-09-11-2'),
            message(2, 'B', 'y', datetime.datetime(2001, 9, 11, 3, tzinfo=UTC), 2, '2001-09-11-1'),
        ]
        with self.assertRaises(ValueError):
            migration.plan(rows)
