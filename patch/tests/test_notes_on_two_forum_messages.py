"""Migration 0041: notes on two messages 0040 added."""
import importlib

from django.test import SimpleTestCase

m40 = importlib.import_module('patch.migrations.0040_add_100_forum_threads')
m41 = importlib.import_module('patch.migrations.0041_notes_on_two_forum_messages')


class NotesOnTwoForumMessagesTests(SimpleTestCase):
    def test_old_notes_are_what_0040_gave(self):
        given = {x['slug']: x['source_notes'] for x in m40.MESSAGES}
        for n in m41.NOTES:
            self.assertEqual(given[n['slug']], n['old'], n['slug'])

    def test_new_notes(self):
        new = {n['slug']: n['new'] for n in m41.NOTES}
        self.assertIn('"January 18, 2023"', new['2023-01-19-1'])
        self.assertIn('January 19, 2023 at 2:16 PM PT', new['2023-01-19-1'])
        for n in m41.NOTES:
            self.assertNotEqual(n['old'], n['new'])
            self.assertEqual(n['new'], n['new'].strip())
