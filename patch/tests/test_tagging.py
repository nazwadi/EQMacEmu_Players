import importlib

from django.test import SimpleTestCase

from patch.tagging import PATCH_TAGS, TAG_PATTERNS, tag_slugs_for

migration = importlib.import_module('patch.migrations.0006_patch_tags')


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

    def test_same_patterns(self):
        self.assertEqual({slug: p.pattern for slug, p in TAG_PATTERNS.items()},
                         {slug: p.pattern for slug, p in migration.TAG_PATTERNS.items()})


class TagKeywordsTests(SimpleTestCase):
    def test_every_shown_keyword_is_matched_by_its_rule(self):
        from patch.tagging import tag_keywords
        keywords = tag_keywords()
        self.assertEqual(set(keywords), set(TAG_PATTERNS))
        for slug, words in keywords.items():
            for word in words:
                self.assertIn(slug, tag_slugs_for(f'A message about {word} today.'), (slug, word))

    def test_optional_last_letter(self):
        from patch.tagging import tag_keywords
        self.assertEqual(tag_keywords()['bugfix'], ['bug', 'fixe', 'fixed', 'correcte', 'corrected', 'crash'])
