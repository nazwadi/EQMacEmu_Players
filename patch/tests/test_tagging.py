import importlib

from django.test import SimpleTestCase

from patch.tagging import PATCH_TAGS, TAG_PATTERNS, tag_slugs_for

migration = importlib.import_module('patch.migrations.0006_patch_tags')
corrected = importlib.import_module('patch.migrations.0018_tag_fix_and_correct_as_bug_fixes')


class TagSlugsTests(SimpleTestCase):
    def test_finds_each_topic(self):
        text = 'Fixed a crash when a Necromancer zoned into an instance while the server restarted.'
        self.assertEqual(tag_slugs_for(text), ['bugfix', 'class_changes', 'zones', 'server'])

    def test_whole_words_only(self):
        self.assertEqual(tag_slugs_for('Debugging the guide quietly.'), [])

    def test_empty_text(self):
        self.assertEqual(tag_slugs_for(None), [])


class MatchesMigrationTests(SimpleTestCase):
    """New messages are tagged the same way migration 0006 tagged the first ones."""

    def test_same_tags(self):
        self.assertEqual(PATCH_TAGS, migration.PATCH_TAGS)

    def test_same_patterns_except_corrected_bugfix(self):
        """Only the Bug Fixes rule has changed since 0006; migration 0018 applied the change to the site."""
        ours = {slug: p.pattern for slug, p in TAG_PATTERNS.items()}
        theirs = {slug: p.pattern for slug, p in migration.TAG_PATTERNS.items()}
        self.assertEqual(ours.pop('bugfix'), corrected.NEW_BUGFIX.pattern)
        self.assertEqual(theirs.pop('bugfix'), corrected.OLD_BUGFIX.pattern)
        self.assertEqual(ours, theirs)


class BugfixWordsTests(SimpleTestCase):
    def test_fix_and_correct(self):
        for text in ('A fix for the bard song.', 'We correct the resist values.', 'Fixed a crash.'):
            self.assertIn('bugfix', tag_slugs_for(text), text)

    def test_not_parts_of_words(self):
        self.assertNotIn('bugfix', tag_slugs_for('A fixture, correctly placed, fixes nothing; incorrect.'))


class TagKeywordsTests(SimpleTestCase):
    def test_every_shown_keyword_is_matched_by_its_rule(self):
        from patch.tagging import tag_keywords
        keywords = tag_keywords()
        self.assertEqual(set(keywords), set(TAG_PATTERNS))
        for slug, words in keywords.items():
            for word in words:
                self.assertIn(slug, tag_slugs_for(f'A message about {word} today.'), (slug, word))

    def test_bugfix_words(self):
        from patch.tagging import tag_keywords
        self.assertEqual(tag_keywords()['bugfix'], ['bug', 'fix', 'fixed', 'correct', 'corrected', 'crash'])

    def test_optional_last_letter(self):
        import re
        from unittest import mock
        from patch import tagging
        with mock.patch.dict(tagging.TAG_PATTERNS, {'bugfix': re.compile(r'\b(bug|fixed?)\b')}, clear=True):
            self.assertEqual(tagging.tag_keywords(), {'bugfix': ['bug', 'fixe', 'fixed']})
