"""Migration 0034: posting times and current addresses for Daybreak Games forum threads."""
import importlib
import re

from django.test import SimpleTestCase

from patch.models import PatchSource

m = importlib.import_module('patch.migrations.0034_forum_posting_times_and_current_links')

LIMITS = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}
POSTED = re.compile(r'^(January|February|March|April|May|June|July|August|September|October|November|December) '
                    r'\d{1,2}, 20\d\d at (1[0-2]|[1-9]):[0-5]\d [AP]M PT$')


class ForumPostingTimeTests(SimpleTestCase):
    def test_each_message_once(self):
        slugs = [slug for slug, path, posted in m.THREADS]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_paths_are_threads(self):
        for slug, path, posted in m.THREADS:
            self.assertRegex(path, r'^[a-z0-9-]+\.\d+/$', slug)
            self.assertLessEqual(len(m.NEW + path), LIMITS['url'])
            self.assertLessEqual(len(m.OLD + path), LIMITS['url'])

    def test_posted_format(self):
        for slug, path, posted in m.THREADS:
            self.assertRegex(posted, POSTED, slug)
            self.assertLessEqual(len(posted), LIMITS['posted'])

    def test_posted_within_a_day_or_two_of_the_message(self):
        """A thread is started on the message's day or up to two days before (notes go up ahead of a patch)."""
        import datetime
        for slug, path, posted in m.THREADS:
            day = datetime.date.fromisoformat(slug[:10])
            when = datetime.datetime.strptime(posted[:-3], '%B %d, %Y at %I:%M %p').date()
            self.assertLessEqual(abs((day - when).days), 2, slug)

    def test_doubtful_ones_left_out(self):
        slugs = [slug for slug, path, posted in m.THREADS]
        for slug in ('2018-12-11-2', '2016-05-20-1', '2017-02-21-1', '2017-12-14-1'):
            self.assertNotIn(slug, slugs)
