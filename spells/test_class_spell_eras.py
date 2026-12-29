"""
Checks on spells/data/class_spell_eras.csv for every class and every level: the expansion each class could first
get each spell in, at the levels TAKP's spell data (the game as of 2002) gives. The levels a class got spells at
changed over the years; if the file moves to another year's levels, these checks and OPEN_QUESTIONS change with it.
"""
import json
from collections import Counter
from unittest import mock

from django.test import SimpleTestCase
from django.urls import reverse

from spells import class_spell_eras as eras

NAMES = {0: 'Classic', 1: 'The Ruins of Kunark', 2: 'The Scars of Velious', 3: 'The Shadows of Luclin',
         4: 'The Planes of Power', 5: 'The Legacy of Ykesha'}
BASES = {'curated', 'curated, Beastlord from Luclin', 'level 61-65', 'TAKP scroll source', 'introduced',
         'unknown'}
# Classes with spells at levels 1-65 in TAKP's spell data; Warriors, Monks and Rogues have none
SPELL_CLASSES = {2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15}

# Rows earlier than the expansion Project Miragul says the spell came out in, kept that way on review (2026-12-29):
# (class_id, spell_id): why
ANCIENT = ('The Ancient spells came out at the very end of Velious, before Luclin, and some drop in Velious '
           '(North Temple of Veeshan)')
TAKP = "TAKP's scroll sources give this expansion"
EARLIER_THAN_MIRAGUL = {
    (2, 2122): ANCIENT,  # Cleric 60 Ancient: Gift of Aegolism
    (2, 2109): ANCIENT,  # Cleric 60 Ancient: High Priest's Bulwark
    (6, 2125): ANCIENT,  # Druid 60 Ancient: Legacy of Blades
    (6, 2126): ANCIENT,  # Druid 60 Ancient: Starfire of Ro
    (8, 1196): ANCIENT,  # Bard 60 Ancient: Lcea's Lament
    (10, 2112): ANCIENT,  # Shaman 60 Ancient: Feral Avatar
    (10, 2113): ANCIENT,  # Shaman 60 Ancient: Scourge of Nife
    (11, 2115): ANCIENT,  # Necromancer 60 Ancient: Lifebane
    (11, 2114): ANCIENT,  # Necromancer 60 Ancient: Master of Death
    (3, 1283): TAKP,  # Paladin 59 Celestial Cleansing: Velious
    (13, 1284): TAKP,  # Magician 59 Valiant Companion: Velious
    (11, 1509): TAKP,  # Necromancer 12 Leach: Classic
    (11, 454): TAKP,  # Necromancer 29 Vampiric Curse: Classic
    (13, 1505): TAKP,  # Magician 20 Renew Summoning: Classic
    (13, 1503): TAKP,  # Magician 44 Modulating Rod: Classic
}

# Decided on review (2026-12-29), where the curated value, TAKP's scroll sources and Project Miragul disagreed:
# (class_id, spell_id): expansion
DECISIONS = {
    (5, 2575): 3,  # Shadow Knight 52 Abduction of Strength: TAKP
    (6, 2021): 2,  # Druid 19 Ring of Surefall Glade: TAKP
    (6, 3580): 4,  # Druid 39 Spirit of Ash: TAKP
    (8, 1450): 2,  # Bard 49 Shield of Songs: TAKP
    (11, 1511): 1,  # Necromancer 12 Scent of Dusk: TAKP
    (11, 1510): 1,  # Necromancer 20 Shadow Compact: TAKP
    (11, 1514): 1,  # Necromancer 24 Rapacious Subversion: TAKP
    (11, 1512): 1,  # Necromancer 24 Scent of Shadow: TAKP
    (11, 1513): 1,  # Necromancer 39 Scent of Darkness: TAKP
    (11, 1508): 1,  # Necromancer 44 Asystole: TAKP
    (11, 1515): 1,  # Necromancer 44 Covetous Subversion: TAKP
    (11, 1391): 2,  # Necromancer 49 Dead Men Floating: TAKP
    (15, 3583): 4,  # Beastlord 19 Tiny Companion: TAKP
    (15, 3568): 4,  # Beastlord 34 Ice Spear: TAKP
    (15, 3569): 4,  # Beastlord 49 Frost Shard: TAKP
    (15, 3570): 4,  # Beastlord 54 Ice Shard: TAKP
    (15, 3689): 5,  # Beastlord 44 Malaria: Project Miragul (nothing in TAKP hands it out)
    (15, 3690): 5,  # Beastlord 52 Bond of the Wild: Project Miragul (nothing in TAKP hands it out)
    **{key: 2 for key, why in EARLIER_THAN_MIRAGUL.items() if why == ANCIENT},
}


def by_class_and_level():
    groups = {}
    for row in eras.rows():
        groups.setdefault((row['class_id'], row['level']), []).append(row)
    return groups


class FileTests(SimpleTestCase):
    def test_columns(self):
        with open(eras.CLASS_SPELL_ERAS_FILE, newline='') as f:
            self.assertEqual(f.readline().strip().split(','), eras.FIELDS)

    def test_one_row_per_class_and_spell(self):
        counts = Counter((row['class_id'], row['spell_id']) for row in eras.rows())
        self.assertEqual([key for key, n in counts.items() if n > 1], [])

    def test_every_spell_class_and_only_those(self):
        self.assertEqual({row['class_id'] for row in eras.rows()}, SPELL_CLASSES)

    def test_names_and_bases(self):
        for row in eras.rows():
            with self.subTest(class_id=row['class_id'], spell=row['spell']):
                self.assertEqual(row['expansion_name'], NAMES.get(row['expansion'], ''))
                self.assertIn(row['basis'], BASES)
                self.assertEqual(row['basis'] == 'unknown', row['expansion'] is None)


class ExpansionTests(SimpleTestCase):
    """Run per class and level, so a failure names both."""

    def test_levels_are_1_to_65(self):
        for (class_id, level) in by_class_and_level():
            with self.subTest(class_id=class_id, level=level):
                self.assertTrue(1 <= level <= 65)

    def test_no_class_gets_a_spell_before_its_level_was_reachable(self):
        # 50 in Classic, 60 through Luclin, 65 in the Planes of Power
        for (class_id, level), rows in by_class_and_level().items():
            for row in rows:
                if row['expansion'] is None:
                    continue
                with self.subTest(class_id=class_id, level=level, spell=row['spell']):
                    self.assertGreaterEqual(row['expansion'], eras.earliest_for_level(level))

    def test_levels_61_to_65_are_planes_of_power(self):
        for (class_id, level), rows in by_class_and_level().items():
            if level > 60:
                for row in rows:
                    with self.subTest(class_id=class_id, level=level, spell=row['spell']):
                        self.assertEqual(row['expansion'], eras.PLANES_OF_POWER)

    def test_beastlords_start_in_luclin(self):
        for (class_id, level), rows in by_class_and_level().items():
            if class_id == eras.BEASTLORD:
                for row in rows:
                    with self.subTest(level=level, spell=row['spell']):
                        self.assertGreaterEqual(row['expansion'], eras.LUCLIN)

    def test_no_later_than_legacy_of_ykesha(self):
        for row in eras.rows():
            if row['expansion'] is not None:
                with self.subTest(class_id=row['class_id'], spell=row['spell']):
                    self.assertLessEqual(row['expansion'], 5)

    def test_no_class_gets_a_spell_before_it_came_out(self):
        for (class_id, level), rows in by_class_and_level().items():
            for row in rows:
                if row['expansion'] is None or row['introduced'] is None:
                    continue
                if (class_id, row['spell_id']) in EARLIER_THAN_MIRAGUL:
                    continue
                with self.subTest(class_id=class_id, level=level, spell=row['spell']):
                    self.assertGreaterEqual(row['expansion'], row['introduced'])

    def test_rows_kept_earlier_than_miragul_still_are(self):
        rows = {(row['class_id'], row['spell_id']): row for row in eras.rows()}
        for key in EARLIER_THAN_MIRAGUL:
            with self.subTest(key=key):
                self.assertLess(rows[key]['expansion'], rows[key]['introduced'])

    def test_review_decisions(self):
        rows = {(row['class_id'], row['spell_id']): row for row in eras.rows()}
        for key, expansion in DECISIONS.items():
            with self.subTest(key=key, spell=rows[key]['spell']):
                self.assertEqual(rows[key]['expansion'], expansion)


class LookupTests(SimpleTestCase):
    def test_a_class_s_expansions(self):
        paladin = eras.class_spell_expansions(3)
        self.assertEqual(paladin[207], eras.LUCLIN)  # Divine Aura, Paladin 51
        self.assertEqual(eras.class_spell_expansions(2)[207], eras.CLASSIC)  # Divine Aura, Cleric 1
        self.assertNotIn(2759, eras.class_spell_expansions(11))  # Undead Pact: nothing found

    def test_earliest_for_level(self):
        self.assertEqual([eras.earliest_for_level(level) for level in (1, 50, 51, 60, 61, 65)],
                         [eras.CLASSIC, eras.CLASSIC, eras.KUNARK, eras.KUNARK, eras.PLANES_OF_POWER,
                          eras.PLANES_OF_POWER])

    def test_class_data_comes_before_spell_expansion_rows(self):
        from spells import utils
        rows = mock.Mock()
        rows.filter.return_value.values_list.return_value = [(207, 0), (999999, 2)]
        with mock.patch.object(utils.SpellExpansion, 'objects', rows):
            self.assertEqual(utils.class_expansions(3, [207, 999999]), {207: eras.LUCLIN, 999999: 2})


class DownloadTests(SimpleTestCase):
    """The CSV and JSON downloads give researchers the file the site uses."""

    def test_csv_is_the_file_itself(self):
        response = self.client.get(reverse('spells:export_class_spell_eras_csv'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="class_spell_eras.csv"', response['Content-Disposition'])
        self.assertEqual(b''.join(response.streaming_content), eras.CLASS_SPELL_ERAS_FILE.read_bytes())

    def test_json_has_every_row_with_the_csv_columns(self):
        response = self.client.get(reverse('spells:export_class_spell_eras_json'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="class_spell_eras.json"', response['Content-Disposition'])
        data = json.loads(response.content)
        self.assertEqual(len(data), len(eras.rows()))
        self.assertTrue(all(list(row) == eras.FIELDS for row in data))
        first = data[0]
        self.assertIsInstance(first['class_id'], int)
        self.assertIsInstance(first['spell_id'], int)
        self.assertTrue(all(row['expansion'] is None or isinstance(row['expansion'], int) for row in data))
