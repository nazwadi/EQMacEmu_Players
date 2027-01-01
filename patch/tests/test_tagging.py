import importlib

from django.test import SimpleTestCase

from patch.tagging import PATCH_TAGS, RETIRED_TOPICS, TAG_PATTERNS, current_topic_slug, is_retired, tag_slugs_for

migration = importlib.import_module('patch.migrations.0006_patch_tags')
corrected = importlib.import_module('patch.migrations.0018_tag_fix_and_correct_as_bug_fixes')
taxonomy = importlib.import_module('patch.migrations.0086_topic_taxonomy')
plurals = importlib.import_module('patch.migrations.0087_plural_topic_words')
narrowed = importlib.import_module('patch.migrations.0088_narrow_server_infrastructure')

# The topics before migration 0086, with the slugs of 0079, for the migrations that stored their messages' tags
TOPICS_BEFORE_0086 = [current_topic_slug(slug) for slug, _ in migration.PATCH_TAGS]


def tags_before_0086(text: str) -> list[str]:
    """The tags the words gave text before migration 0086: 0006's rules with 0018's Bug Fixes, 0079's slugs."""
    patterns = dict(migration.TAG_PATTERNS, bugfix=corrected.NEW_BUGFIX)
    return [current_topic_slug(slug) for slug, _ in migration.PATCH_TAGS if patterns[slug].search(text or '')]


class TagSlugsTests(SimpleTestCase):
    def test_finds_each_topic(self):
        text = 'Fixed a crash when a Necromancer zoned into an instance while the server restarted.'
        self.assertEqual(tag_slugs_for(text), ['bug-fixes', 'class-changes', 'zones', 'server-infrastructure'])

    def test_whole_words_only(self):
        self.assertEqual(tag_slugs_for('Debugging the guide quietly.'), [])

    def test_empty_text(self):
        self.assertEqual(tag_slugs_for(None), [])

    def test_the_four_topics_of_0086(self):
        self.assertEqual(tag_slugs_for('New AAs for the NPCs of the quest on progression servers.'),
                         ['alternate-advancement', 'npcs', 'quests-and-events', 'progression-servers'])
        self.assertEqual(tag_slugs_for('Time-Locked Progression: the Anniversary Event and two tasks.'),
                         ['quests-and-events', 'progression-servers'])

    def test_plural_words(self):
        self.assertEqual(tag_slugs_for('Fixes for crashes in zones, spells, items and tradeskills.'),
                         ['bug-fixes', 'spells', 'items', 'zones', 'tradeskills'])

    def test_a_task_bar_is_not_a_task(self):
        self.assertEqual(tag_slugs_for('The window no longer covers the task bar or task bars.'), [])
        self.assertEqual(tag_slugs_for('A task bar fix, and a new task.'), ['bug-fixes', 'quests-and-events'])

    def test_no_new_content(self):
        self.assertNotIn('new-content', TAG_PATTERNS)
        self.assertEqual(tag_slugs_for('A new zone, a new spell and a new item.'), ['spells', 'items', 'zones'])


class MatchesMigrationTests(SimpleTestCase):
    """New messages are tagged the same way migrations 0006, 0018, 0086 and 0087 tagged the ones on the site."""

    def test_same_tags(self):
        # 0079 renamed four slugs; 0086 retired New Content and added four topics
        added = {slug: name for slug, (name, _) in taxonomy.TOPICS.items()}
        before = [(current_topic_slug(slug), name) for slug, name in migration.PATCH_TAGS]
        self.assertEqual(sorted(PATCH_TAGS), sorted([(s, n) for s, n in before if s not in RETIRED_TOPICS]
                                                    + list(added.items())))
        self.assertEqual(RETIRED_TOPICS, {taxonomy.NEW_CONTENT[0]: taxonomy.NEW_CONTENT[1]})

    def test_the_patterns_are_the_migrations(self):
        """Each rule is 0006's, with 0018's Bug Fixes and 0087's plurals, or one of 0086's new topics."""
        theirs = {current_topic_slug(slug): p.pattern for slug, p in migration.TAG_PATTERNS.items()}
        theirs['bug-fixes'] = corrected.NEW_BUGFIX.pattern
        del theirs['new-content']
        for slug, pattern in plurals.OLD.items():
            self.assertEqual(theirs[slug], pattern.pattern, slug)
            theirs[slug] = plurals.NOW[slug].pattern
        theirs.update({slug: p.pattern for slug, (_, p) in taxonomy.TOPICS.items()})
        self.assertEqual({slug: p.pattern for slug, p in TAG_PATTERNS.items()}, theirs)

    def test_the_exceptions_are_0086s(self):
        from patch.tagging import TAG_EXCEPTIONS
        self.assertEqual({slug: p.pattern for slug, p in TAG_EXCEPTIONS.items()},
                         {slug: p.pattern for slug, p in taxonomy.EXCEPTIONS.items()})

    def test_before_0086_helper(self):
        self.assertEqual(tags_before_0086('A new zone and a new item fix.'), ['bug-fixes', 'new-content', 'items',
                                                                              'zones'])


class BugfixWordsTests(SimpleTestCase):
    def test_fix_and_correct(self):
        for text in ('A fix for the bard song.', 'We correct the resist values.', 'Fixed a crash.'):
            self.assertIn('bug-fixes', tag_slugs_for(text), text)

    def test_not_parts_of_words(self):
        self.assertNotIn('bug-fixes', tag_slugs_for('A fixture, correctly placed, is fixing nothing; incorrect.'))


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
        self.assertEqual(tag_keywords()['bug-fixes'],
                         ['bug', 'fix', 'fixed', 'correct', 'corrected', 'crash', 'fixes', 'bugs', 'crashes'])

    def test_exception_words(self):
        from patch.tagging import tag_exception_words
        self.assertEqual(tag_exception_words(), {'quests-and-events': ['task bar', 'task bars']})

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
                         {slug: name for slug, name in PATCH_TAGS + list(RETIRED_TOPICS.items())
                          if slug in RENAMED_TOPICS.values()})

    def test_retired_by_either_slug(self):
        self.assertTrue(is_retired('new-content'))
        self.assertTrue(is_retired('content'))
        self.assertFalse(is_retired('zones'))


class TaxonomyMigrationTests(SimpleTestCase):
    """Migration 0086's lists: every exception and hand addition names a real topic and a rule it changes."""

    def test_excluded_and_hand_added_name_the_new_topics(self):
        self.assertLessEqual(set(taxonomy.EXCLUDED), set(taxonomy.TOPICS))
        self.assertLessEqual(set(taxonomy.HAND_ADDED), set(taxonomy.TOPICS))
        for topic, reasons in taxonomy.EXCLUDED.items():
            self.assertTrue(all(reasons.values()), topic)

    def test_hand_added_lines_dont_match_the_words(self):
        """A hand addition is only needed where the words miss the message."""
        for topic, added in taxonomy.HAND_ADDED.items():
            for slug, (heading, line) in added.items():
                self.assertFalse(taxonomy.matches(topic, heading + '\n' + line), slug)

    def test_task_bar(self):
        self.assertFalse(taxonomy.matches('quests-and-events', 'Moved to the task bar.'))
        self.assertTrue(taxonomy.matches('quests-and-events', 'A new task.'))

    def test_new_content_messages_are_unique_slugs(self):
        self.assertEqual(len(taxonomy.NEW_CONTENT_MESSAGES), len(set(taxonomy.NEW_CONTENT_MESSAGES)))


class PluralMigrationTests(SimpleTestCase):
    def test_only_the_new_words(self):
        self.assertTrue(plurals.only_new_words('zones', 'Two new zones per day.'))
        self.assertFalse(plurals.only_new_words('zones', 'Two new zones and a zone line.'))
        self.assertFalse(plurals.only_new_words('items', 'An item.'))

    def test_lists_name_its_topics(self):
        self.assertLessEqual(set(plurals.EXCLUDED), set(plurals.WORDS))
        self.assertLessEqual(set(plurals.ALREADY_TAGGED), set(plurals.WORDS))
        for topic, excluded in plurals.EXCLUDED.items():
            self.assertFalse(set(excluded) & set(plurals.ALREADY_TAGGED.get(topic, [])), topic)


class NarrowedServerInfrastructureTests(SimpleTestCase):
    def test_each_removal_quotes_a_server_sense(self):
        import re
        self.assertEqual(len(narrowed.REMOVED), 100)
        for slug, (sense, words) in narrowed.REMOVED.items():
            self.assertLessEqual(set(sense.split('+')), {'ruleset', 'select', 'side'}, slug)
            self.assertRegex(words, re.compile(r'\bservers?\b', re.I), slug)
