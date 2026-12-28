"""Migration 0036: Daybreak Games forum threads credited for 91 messages, and four fixes."""
import datetime
import importlib
import re

from django.test import SimpleTestCase

from patch.models import PatchSource

m = importlib.import_module('patch.migrations.0036_credit_forum_threads_and_fix_four_mistakes')
times = importlib.import_module('patch.migrations.0034_forum_posting_times_and_current_links')
LIMITS = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}


class ForumCreditTests(SimpleTestCase):
    def test_each_message_and_thread_once(self):
        slugs = [c[0] for c in m.CREDITS]
        paths = [c[2] for c in m.CREDITS]
        self.assertEqual(len(m.CREDITS), 91)
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertEqual(len(paths), len(set(paths)))

    def test_not_already_credited_by_0034(self):
        self.assertFalse({c[0] for c in m.CREDITS} & {t[0] for t in times.THREADS})

    def test_fields(self):
        for slug, fp, path, posted, note in m.CREDITS:
            self.assertRegex(fp, r'^[0-9a-f]{12}$', slug)
            self.assertRegex(path, r'^[a-z0-9-]+\.\d+/$', slug)
            self.assertRegex(posted, r'^[A-Z][a-z]+ \d{1,2}, 20\d\d at (1[0-2]|[1-9]):[0-5]\d [AP]M PT$', slug)
            self.assertLessEqual(len(m.FORUM + path), LIMITS['url'])
            self.assertLessEqual(len(posted), LIMITS['posted'])
            self.assertLessEqual(len(note), LIMITS['note'])

    def test_posted_near_the_message_date(self):
        """Notes go up ahead of an update (April 1, 2019's three days early), never more than a day after."""
        for slug, fp, path, posted, note in m.CREDITS:
            when = datetime.datetime.strptime(posted[:-3], '%B %d, %Y at %I:%M %p').date()
            days_before = (datetime.date.fromisoformat(slug[:10]) - when).days
            self.assertTrue(-1 <= days_before <= 3, slug)

    def test_fixes(self):
        slug, old, new, posted = m.LINK_FIX
        self.assertEqual(slug, '2018-12-11-2')
        self.assertTrue(new.startswith(m.FORUM) and new.endswith('.253200/'))
        self.assertTrue(old.endswith('.253191/'))
        self.assertEqual(m.TO_HOTFIX, ['2012-11-30-1', '2021-07-26-1'])
        self.assertNotEqual(m.PART_OLD, m.PART_NEW)
        self.assertLessEqual(len(m.PART_NEW), LIMITS['note'])
