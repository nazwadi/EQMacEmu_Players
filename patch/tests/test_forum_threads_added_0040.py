"""Migration 0040: 100 more forum threads the site didn't have, added as messages."""
import datetime
import importlib
import re

from django.test import SimpleTestCase

from patch.management.commands.import_patches import classify_patch_type, get_expansion
from patch.models import EXPANSION_CHOICES, PatchMessage, PatchSource
from patch.tagging import current_topic_slug
from patch.tests.test_tagging import TOPICS_BEFORE_0086, tags_before_0086

m = importlib.import_module('patch.migrations.0040_add_100_forum_threads')
m34 = importlib.import_module('patch.migrations.0034_forum_posting_times_and_current_links')
m36 = importlib.import_module('patch.migrations.0036_credit_forum_threads_and_fix_four_mistakes')
m39 = importlib.import_module('patch.migrations.0039_add_56_forum_threads')
LIMITS = {f.name: f.max_length for f in PatchMessage._meta.fields + PatchSource._meta.fields if getattr(f, 'max_length', None)}
POSTED = re.compile(r'^([A-Z][a-z]+ \d{1,2}, 20\d\d) at (1[0-2]|[1-9]):[0-5]\d [AP]M PT$')
NOTICE = '2023-03-20-1'  # "Update: Further Clarification on Recent AA Changes": no date in its title or post


def thread_id(path):
    return int(re.search(r'\.(\d+)/$', path).group(1))


def long_date(day):
    return f"{day.strftime('%B')} {day.day}, {day.year}"


class ForumThreadsAdded0040Tests(SimpleTestCase):
    def test_counts_and_uniqueness(self):
        self.assertEqual(len(m.MESSAGES), 100)
        for key in ('slug', 'title', 'thread', 'text'):
            self.assertEqual(len({x[key] for x in m.MESSAGES}), 100, key)

    def test_threads_not_already_on_the_site(self):
        known = ({thread_id(t[1]) for t in m34.THREADS} | {thread_id(c[2]) for c in m36.CREDITS} | {253200}
                 | {thread_id(x['thread']) for x in m39.MESSAGES})
        self.assertFalse({thread_id(x['thread']) for x in m.MESSAGES} & known)
        self.assertFalse({x['slug'] for x in m.MESSAGES} & {x['slug'] for x in m39.MESSAGES})
        self.assertFalse({x['title'] for x in m.MESSAGES} & {x['title'] for x in m39.MESSAGES})

    def test_fields(self):
        expansions = {code for code, _ in EXPANSION_CHOICES}
        for x in m.MESSAGES:
            f = m.fields(x)
            self.assertRegex(x['slug'], r'^\d{4}-\d\d-\d\d-\d+$')
            if x['slug'] == NOTICE:
                self.assertEqual((x['patch_type'], x['date_basis']), ('news', 'posted'))
            else:
                self.assertEqual(x['patch_type'], classify_patch_type(x['title']), x['slug'])
                self.assertEqual(x['date_basis'], 'unknown', x['slug'])
            self.assertEqual(f['date_basis'], x['date_basis'])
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
            if x['slug'] == NOTICE:
                self.assertEqual(x['title'], f"{x['header']} ({long_date(day)})")
            elif x['slug'] == '2024-12-10-2':  # the day's second hotfix thread
                self.assertEqual(x['title'], f"Hotfix Notes: {long_date(day)} (2)")
            else:
                self.assertTrue(x['title'].endswith(long_date(day)), x['slug'])

    def test_posted_near_the_date(self):
        """Game update notes went up as much as six days ahead (November 15, 2023); one hotfix's a day after."""
        for x in m.MESSAGES:
            posted = datetime.datetime.strptime(POSTED.match(x['posted']).group(1), '%B %d, %Y').date()
            days_ahead = (datetime.date.fromisoformat(x['slug'][:10]) - posted).days
            if x['slug'] == NOTICE:
                self.assertEqual(days_ahead, 0)
            else:
                self.assertTrue(-1 <= days_ahead <= 6, x['slug'])

    def test_text(self):
        for x in m.MESSAGES:
            t = x['text']
            self.assertEqual(t, t.strip(), x['slug'])
            self.assertNotIn('​', t)
            self.assertNotIn('_____', t)
            self.assertNotIn('~~', t)
            self.assertNotIn('\n\n\n\n', t)
            self.assertNotRegex(t, r'<[a-zA-Z/][^>]*>', x['slug'])
            self.assertFalse(t.startswith(x['header']), x['slug'])

    def test_source_notes(self):
        notes = {x['slug']: x['source_notes'] for x in m.MESSAGES if x['source_notes']}
        self.assertEqual(notes, {'2023-01-19-1': 'The post opens with the date line "January 18, 2023"; the thread\'s '
                                 'title and its posting time (January 19, 2023 at 2:16 PM PT) give January 19, 2023.'})

    def test_tags(self):
        valid = set(TOPICS_BEFORE_0086)  # the topics when the migration ran
        for x in m.MESSAGES:
            tags = [current_topic_slug(t) for t in x['tags']]  # stored with the slugs before 0079
            self.assertEqual(tags, tags_before_0086(x['text']), x['slug'])
            self.assertLessEqual(set(tags), valid)
