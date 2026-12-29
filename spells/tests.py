from types import SimpleNamespace

from django.test import SimpleTestCase, TestCase
from .se_utils import describe_se_ac
from .sources import scroll_items
from .utils import get_class_spell_list, group_class_spells, usable_spell_level

class SpellTests(TestCase):
    def test_ACSpell(self):
        description = describe_se_ac('AC', -103, -115, 53, 65)
        self.assertEqual(description, "Decrease AC for Cloth Casters by 40 (L53) to 44 (L65), Everyone else by 29 (L53) to 33 (L65)")


def spell(spell_id, name, **levels):
    """A spells_new row with every class at 255 except the classes<N>=level given."""
    fields = {f"classes{n}": 255 for n in range(1, 16)}
    fields.update(levels)
    fields.setdefault("not_player_spell", 0)
    return SimpleNamespace(id=spell_id, name=name, custom_icon=1, mana=10, skill=14, target_type=5, **fields)


class ClassSpellListTests(SimpleTestCase):
    def test_usable_spell_level(self):
        self.assertEqual([usable_spell_level(level) for level in (None, 0, 1, 60, 61, 65, 66, 127, 254, 255)],
                         [False, False, True, True, True, True, False, False, False, False])

    def test_groups_by_level_through_65(self):
        spells = [spell(1, "Minor", classes12=1), spell(2, "Also Minor", classes12=1),
                  spell(3, "Sixty", classes12=60), spell(4, "Planar", classes12=65)]
        scrolls = {1: [(101, "Spell: Minor")], 2: [(102, "Spell: Also Minor")], 3: [(103, "Spell: Sixty")],
                   4: [(104, "Spell: Planar"), (105, "Spell: Planar")]}
        spell_list = group_class_spells(spells, 12, scrolls, {})
        self.assertEqual(list(spell_list), [1, 60, 65])
        self.assertEqual([entry["spell_id"] for entry in spell_list[1]], [1, 2])
        self.assertEqual(spell_list[65][0]["scrolls"], [(104, "Spell: Planar"), (105, "Spell: Planar")])
        self.assertEqual(spell_list[65][0]["level"], 65)

    def test_leaves_out_levels_the_class_cant_reach(self):
        spells = [spell(1, "AA only", classes2=254), spell(2, "Other class", classes2=255, classes6=10),
                  spell(3, "Unset", classes2=0)]
        scrolls = {1: [(101, "a")], 2: [(102, "b")], 3: [(103, "c")]}
        self.assertEqual(group_class_spells(spells, 2, scrolls, {}), {})

    def test_needs_a_scroll_or_the_spell_book(self):
        spells = [spell(1, "Scroll", classes14=8), spell(2, "No scroll", classes14=8),
                  spell(3, "Scribed without scroll", classes14=8)]
        spell_list = group_class_spells(spells, 14, {1: [(101, "Spell: Scroll")]}, {}, scribed_spell_ids=[3])
        self.assertEqual([entry["spell_id"] for entry in spell_list[8]], [1, 3])
        self.assertEqual(spell_list[8][1]["scrolls"], [])

    def test_leaves_out_non_player_spells_unless_scribed(self):
        # Harm Touch (88) has a scroll item but is not_player_spell; a Shadow Knight casts it as an ability
        spells = [spell(88, "Harm Touch", classes5=1, not_player_spell=1),
                  spell(89, "Scribed NPC spell", classes5=1, not_player_spell=1)]
        scrolls = {88: [(15088, "Spell: Harm Touch")], 89: [(15089, "x")]}
        self.assertEqual(group_class_spells(spells, 5, scrolls, {}), {})
        spell_list = group_class_spells(spells, 5, scrolls, {}, scribed_spell_ids=[89])
        self.assertEqual([entry["spell_id"] for entry in spell_list[1]], [89])

    def test_server_content_leaves_out_later_expansions_and_levels_unless_scribed(self):
        from common.expansion import ServerContent
        spells = [spell(1, "Luclin", classes12=55), spell(2, "Planar", classes12=55), spell(3, "Unmapped", classes12=55),
                  spell(4, "Sixty-one", classes12=61), spell(5, "Scribed planar", classes12=58)]
        scrolls = {n: [(100 + n, "s")] for n in range(1, 6)}
        expansions = {1: 3, 2: 4, 4: 3, 5: 4}
        spell_list = group_class_spells(spells, 12, scrolls, expansions, scribed_spell_ids=[5],
                                        content=ServerContent(3, 60))
        self.assertEqual({level: [e["spell_id"] for e in entries] for level, entries in spell_list.items()},
                         {55: [1, 3], 58: [5]})
        self.assertEqual(len(group_class_spells(spells, 12, scrolls, expansions)), 3)

    def test_class_column_lists_usable_classes_only(self):
        entry = group_class_spells([spell(1, "Shared", classes2=34, classes3=39, classes6=254, classes15=65)],
                                   2, {1: [(101, "s")]}, {})[34][0]
        self.assertEqual(entry["classes"], [("CLR", 34), ("PAL", 39), ("BST", 65)])

    def test_expansion_unknown_unless_mapped(self):
        spell_list = group_class_spells([spell(1, "Mapped", classes13=1), spell(2, "Unmapped", classes13=1)],
                                        13, {1: [(101, "a")], 2: [(102, "b")]}, {1: 0})
        self.assertEqual([entry["expansion"] for entry in spell_list[1]], [0, None])

    def test_no_query_for_non_player_classes(self):
        # SimpleTestCase fails any database query, so these must return before querying
        self.assertEqual(get_class_spell_list(0), {})
        self.assertEqual(get_class_spell_list(16), {})
        self.assertEqual(scroll_items([]), {})
