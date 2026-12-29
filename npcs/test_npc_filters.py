from django.test import SimpleTestCase

from npcs.templatetags.npc_filters import clean_name


class CleanNameTests(SimpleTestCase):
    def test_underscores_and_hash(self):
        self.assertEqual(clean_name('#Grummus'), 'Grummus')
        self.assertEqual(clean_name('Aerin`Dar'), 'Aerin`Dar')
        self.assertEqual(clean_name('Rallos_Zek_the_Warlord'), 'Rallos Zek the Warlord')

    def test_underscore_only_names(self):
        # potimea's NPCs are all named '_' to '_____' (body type 11, no name in game)
        for name in ('_', '__', '_____', '#_'):
            self.assertEqual(clean_name(name), '(no name)')

    def test_empty(self):
        self.assertEqual(clean_name(''), '')
        self.assertIsNone(clean_name(None))
