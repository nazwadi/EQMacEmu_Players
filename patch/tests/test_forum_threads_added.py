"""Migration 0039: 56 forum threads the site didn't have, added as messages."""
import datetime
import importlib
import re

from django.test import SimpleTestCase

from patch.management.commands.import_patches import classify_patch_type, get_expansion
from patch.models import EXPANSION_CHOICES, PatchMessage, PatchSource
from patch.tagging import current_topic_slug
from patch.tests.test_tagging import TOPICS_BEFORE_0086, tags_before_0086

m = importlib.import_module('patch.migrations.0039_add_56_forum_threads')
m34 = importlib.import_module('patch.migrations.0034_forum_posting_times_and_current_links')
m36 = importlib.import_module('patch.migrations.0036_credit_forum_threads_and_fix_four_mistakes')
LIMITS = {f.name: f.max_length for f in PatchMessage._meta.fields + PatchSource._meta.fields if getattr(f, 'max_length', None)}
POSTED = re.compile(r'^([A-Z][a-z]+ \d{1,2}, 20\d\d) at (1[0-2]|[1-9]):[0-5]\d [AP]M PT$')


def thread_id(path):
    return int(re.search(r'\.(\d+)/$', path).group(1))


class ForumThreadsAddedTests(SimpleTestCase):
    def test_counts_and_uniqueness(self):
        self.assertEqual(len(m.MESSAGES), 56)
        for key in ('slug', 'title', 'thread', 'text'):
            self.assertEqual(len({x[key] for x in m.MESSAGES}), 56, key)

    def test_threads_not_already_credited(self):
        known = {thread_id(t[1]) for t in m34.THREADS} | {thread_id(c[2]) for c in m36.CREDITS} | {253200}
        self.assertFalse({thread_id(x['thread']) for x in m.MESSAGES} & known)

    def test_fields(self):
        expansions = {code for code, _ in EXPANSION_CHOICES}
        for x in m.MESSAGES:
            f = m.fields(x)
            self.assertRegex(x['slug'], r'^\d{4}-\d\d-\d\d-\d+$')
            self.assertEqual(x['patch_type'], classify_patch_type(x['title']), x['slug'])
            self.assertEqual(x['expansion'], get_expansion(f['patch_date']), x['slug'])
            self.assertIn(x['expansion'], expansions)
            self.assertLessEqual(len(x['title']), LIMITS['title'])
            self.assertLessEqual(len(x['header']), LIMITS['header'])
            self.assertLessEqual(len(m.FORUM + x['thread']), LIMITS['url'])
            self.assertLessEqual(len(x['note']), LIMITS['note'])
            self.assertRegex(x['posted'], POSTED)

    def test_title_names_the_messages_date(self):
        for x in m.MESSAGES:
            day = datetime.date.fromisoformat(x['slug'][:10])
            self.assertTrue(x['title'].endswith(f"{day.strftime('%B')} {day.day}, {day.year}"), x['slug'])

    def test_posted_near_the_date(self):
        """Notes go up as much as two days ahead; a few hotfix notes went up after (August 29, 2013's six days)."""
        for x in m.MESSAGES:
            posted = datetime.datetime.strptime(POSTED.match(x['posted']).group(1), '%B %d, %Y').date()
            days_ahead = (datetime.date.fromisoformat(x['slug'][:10]) - posted).days
            self.assertTrue(-6 <= days_ahead <= 2, x['slug'])

    def test_text(self):
        for x in m.MESSAGES:
            t = x['text']
            self.assertEqual(t, t.strip(), x['slug'])
            self.assertNotIn('​', t)
            self.assertNotIn('_____', t)
            self.assertNotIn('\n\n\n\n', t)
            self.assertNotRegex(t, r'<[a-zA-Z/][^>]*>', x['slug'])
            self.assertEqual(t.count('~~') % 2, 0, x['slug'])
            self.assertEqual(bool(x['source_notes']), '~~' in t, x['slug'])

    def test_tags(self):
        valid = set(TOPICS_BEFORE_0086)  # the topics when the migration ran
        for x in m.MESSAGES:
            tags = [current_topic_slug(t) for t in x['tags']]  # stored with the slugs before 0079
            self.assertEqual(tags, tags_before_0086(x['text']), x['slug'])
            self.assertLessEqual(set(tags), valid)
