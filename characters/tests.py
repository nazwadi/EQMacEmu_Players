import re

from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from common.models.characters import Characters
from common.models.characters import CharacterKeyring


def spell_entry(spell_id, level, expansion=None, scrolls=()):
    return {"spell_id": spell_id, "name": f"Spell {spell_id}", "level": level, "custom_icon": 1,
            "classes": [("WIZ", level)], "mana": 10, "skill": 14, "target_type": 5,
            "scrolls": list(scrolls), "expansion": expansion}


class SpellsTabTests(SimpleTestCase):
    def render(self, spell_list, character_spells=()):
        return render_to_string("characters/spells.html",
                                {"spell_list": spell_list, "character_spells": set(character_spells)})

    def test_one_header_and_option_per_level(self):
        html = self.render({9: [spell_entry(1, 9)], 65: [spell_entry(2, 65), spell_entry(3, 65)]})
        self.assertEqual(re.findall(r'data-level-header="(\d+)"', html), ["9", "65"])
        self.assertEqual(re.findall(r'<option value="(\d+)">Level', html), ["9", "65"])
        self.assertEqual(re.findall(r'data-spell-row="true"[^>]*data-level="(\d+)"', html), ["9", "65", "65"])

    def test_scribed_spells_are_green(self):
        html = self.render({60: [spell_entry(1, 60), spell_entry(2, 60)]}, character_spells=[2])
        self.assertIn('href="/spells/view/2"\n                                           style="color: #00FF00;', html)
        self.assertIn('href="/spells/view/1"\n                                           style="color: #FFF;', html)

    def test_expansion_cell_and_filter_value(self):
        html = self.render({61: [spell_entry(1, 61, expansion=4), spell_entry(2, 61)]})
        self.assertEqual(re.findall(r'data-expansion="([^"]*)"', html), ["4", ""])
        self.assertIn('alt="Planes expansion"', html)
        self.assertIn(">Unknown<", html)

    def test_class_skill_target_and_scroll_columns(self):
        html = self.render({12: [spell_entry(1, 12, scrolls=[(15001, "Spell: Spell 1")])]})
        self.assertIn("<span>WIZ&nbsp;(12)</span>", html)
        self.assertIn("<td>Conjuration</td>", html)
        self.assertIn("<td>Single</td>", html)
        self.assertIn('href="/items/view/15001"', html)
        self.assertIn("Spell: Spell 1&nbsp;(15001)", html)


# class CharacterKeyringTest(TestCase):
#     def setUp(self):
#         c = Characters.objects.create()
#         CharacterKeyring.objects.create(id=c, item_id='2803')
#
#     def test_character_keyring(self):
#         value = CharacterKeyring.objects.get(id='1')
#         self.assertEqual(value.item_id, '2803')

