"""Migration 0037: 22 forum-credited messages get their forum post's text, with the old copies' extras as notes."""
import importlib
import re

from django.test import SimpleTestCase

from patch.management.commands.import_patches import overlap, text_key

m = importlib.import_module('patch.migrations.0037_forum_post_text_for_22_messages')
m36 = importlib.import_module('patch.migrations.0036_credit_forum_threads_and_fix_four_mistakes')
CREDITS = {c[0]: c for c in m36.CREDITS}


class ForumPostTextTests(SimpleTestCase):
    def test_each_message_once_and_credited_by_0036(self):
        slugs = [x['slug'] for x in m.MESSAGES]
        self.assertEqual(len(slugs), 22)
        self.assertEqual(len(slugs), len(set(slugs)))
        for x in m.MESSAGES:
            self.assertEqual(x['forum_note_before'], CREDITS[x['slug']][4], x['slug'])
            self.assertEqual(m.fingerprint(x['old_text']), CREDITS[x['slug']][1], x['slug'])

    def test_fingerprints(self):
        for x in m.MESSAGES:
            self.assertEqual(m.fingerprint(x['text']), x['new_fp'], x['slug'])
            self.assertEqual(m.fingerprint(x['old_text']), x['old_fp'], x['slug'])
            self.assertNotEqual(x['text'], x['old_text'], x['slug'])

    def test_text_is_the_post_without_its_date_line(self):
        for x in m.MESSAGES:
            first = x['text'].split('\n', 1)[0]
            self.assertNotRegex(first, r'^[A-Z][a-z]+ \d{1,2}(st|nd|rd|th)?, \d{4}$', x['slug'])
            self.assertNotIn('_____', x['text'], x['slug'])
            self.assertEqual(x['text'], x['text'].strip(), x['slug'])
            self.assertNotIn('\n\n\n\n', x['text'], x['slug'])

    def test_notes_keep_the_old_notes_and_quote_the_old_copy(self):
        for x in m.MESSAGES:
            self.assertTrue(x['notes'].startswith(x['old_notes'] + '. That copy'), x['slug'])
            for quoted in re.findall(r'"([^"]+)"', x['notes'][len(x['old_notes']):]):
                if 'forum post has' in x['notes'] and text_key(quoted) in text_key(x['text']):
                    continue  # the forum post's own wording, quoted for comparison
                self.assertIn(text_key(quoted), text_key(x['old_text']), (x['slug'], quoted))

    def test_forum_notes_are_edit_times_or_blank(self):
        for x in m.MESSAGES:
            self.assertRegex(x['forum_note'], r'^(|Last edited [A-Z][a-z]+ \d{1,2}, 20\d\d at (1[0-2]|[1-9]):[0-5]\d [AP]M PT\.)$')
        self.assertEqual(sum(bool(x['forum_note']) for x in m.MESSAGES), 4)

    def test_each_text_is_its_own_message(self):
        """Every line of the old text but the extras the notes quote is in the new text, and the texts all differ."""
        self.assertEqual(len({x['text'] for x in m.MESSAGES}), len(m.MESSAGES))
        for x in m.MESSAGES:
            new = text_key(x['text'])
            missing = [line for line in x['old_text'].splitlines() if text_key(line) and text_key(line) not in new]
            self.assertLessEqual(len(missing), 3, (x['slug'], missing))
            self.assertGreater(overlap(text_key(x['old_text']), new), 0.8, x['slug'])
            for line in missing:
                quoted = [text_key(q) for q in re.findall(r'"([^"]+)"', x['notes'])]
                self.assertTrue(line.startswith('http') or any(q and (q in text_key(line) or text_key(line) in q) for q in quoted),
                                (x['slug'], line))

