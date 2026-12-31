import importlib

from django.test import SimpleTestCase

from patch.tagging import PATCH_TAGS, TAG_PATTERNS, current_topic_slug, tag_slugs_for

migration = importlib.import_module('patch.migrations.0006_patch_tags')
corrected = importlib.import_module('patch.migrations.0018_tag_fix_and_correct_as_bug_fixes')


class TagSlugsTests(SimpleTestCase):
    def test_finds_each_topic(self):
        text = 'Fixed a crash when a Necromancer zoned into an instance while the server restarted.'
        self.assertEqual(tag_slugs_for(text), ['bug-fixes', 'class-changes', 'zones', 'server-infrastructure'])

    def test_whole_words_only(self):
        self.assertEqual(tag_slugs_for('Debugging the guide quietly.'), [])

    def test_empty_text(self):
        self.assertEqual(tag_slugs_for(None), [])


class MatchesMigrationTests(SimpleTestCase):
    """New messages are tagged the same way migration 0006 tagged the first ones."""

    def test_same_tags(self):
        # 0079 renamed four slugs; the topics and their names are 0006's
        self.assertEqual(PATCH_TAGS, [(current_topic_slug(slug), name) for slug, name in migration.PATCH_TAGS])

    def test_same_patterns_except_corrected_bugfix(self):
        """Only the Bug Fixes rule has changed since 0006; migration 0018 applied the change to the site."""
        ours = {slug: p.pattern for slug, p in TAG_PATTERNS.items()}
        theirs = {current_topic_slug(slug): p.pattern for slug, p in migration.TAG_PATTERNS.items()}
        self.assertEqual(ours.pop('bug-fixes'), corrected.NEW_BUGFIX.pattern)
        self.assertEqual(theirs.pop('bug-fixes'), corrected.OLD_BUGFIX.pattern)
        self.assertEqual(ours, theirs)


class BugfixWordsTests(SimpleTestCase):
    def test_fix_and_correct(self):
        for text in ('A fix for the bard song.', 'We correct the resist values.', 'Fixed a crash.'):
            self.assertIn('bug-fixes', tag_slugs_for(text), text)

    def test_not_parts_of_words(self):
        self.assertNotIn('bug-fixes', tag_slugs_for('A fixture, correctly placed, fixes nothing; incorrect.'))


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
        self.assertEqual(tag_keywords()['bug-fixes'], ['bug', 'fix', 'fixed', 'correct', 'corrected', 'crash'])

    def test_optional_last_letter(self):
        import re
        from unittest import mock
        from patch import tagging
        with mock.patch.dict(tagging.TAG_PATTERNS, {'bug-fixes': re.compile(r'\b(bug|fixed?)\b')}, clear=True):
            self.assertEqual(tagging.tag_keywords(), {'bug-fixes': ['bug', 'fixe', 'fixed']})


class TopicRenameMigrationTests(SimpleTestCase):
    """0079 renames exactly the slugs RENAMED_TOPICS names, so old addresses and links find their topics."""

    def test_the_migration_and_the_map_agree(self):
        from patch.tagging import RENAMED_TOPICS
        rename = importlib.import_module('patch.migrations.0079_topic_slugs_match_their_labels')
        self.assertEqual({old: new for old, new, _ in rename.RENAMES}, RENAMED_TOPICS)
        self.assertEqual({new: name for _, new, name in rename.RENAMES},
                         {slug: name for slug, name in PATCH_TAGS if slug in RENAMED_TOPICS.values()})
