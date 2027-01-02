"""
The zone reference page: zones.reference (the game data, its eras and its cache), zones.zem (TAKP's ZEMs), the zone
guide (models, the copy of the old ZonePage table), zones.exports and zones.views. The tests run without a database:
the game data comes from a fake cursor and the site records are stubbed (the dev database user can't create test
databases).
"""
import csv
import datetime
import hashlib
import importlib
import io
import json
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from zones import exports, reference, zem
from zones.management.commands import zone_guide_headings
from zones.models import GUIDE_PLACEMENTS, ZoneExperienceModifier, ZoneFact, ZoneSection, is_placeholder

LOCMEM = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'zones-tests'}}
ALL = frozenset(reference.ERA_VALUES)


def spawn_row(spawn2_id, npc_id, name, **extra):
    row = {'spawn2_id': spawn2_id, 'spawngroupID': spawn2_id * 10, 'x': 10.4, 'y': -20.6, 'z': 3.0,
           'respawntime': 400, 'variance': 0, 'enabled': 1, 'spawn_condition': 0, 'min_expansion': -1,
           'max_expansion': -1, 'content_flags': None, 'content_flags_disabled': None, 'chance': 100, 'mintime': 0,
           'maxtime': 0, 'se_min': -1, 'se_max': -1, 'se_flags': None, 'se_flags_off': None, 'npc_id': npc_id,
           'name': name, 'lastname': None, 'race': 1, 'npc_class': 1, 'gender': 0, 'level': 10, 'maxlevel': 0,
           'hp': 500, 'MR': 10, 'CR': 11, 'FR': 12, 'DR': 13, 'PR': 14, 'merchant_id': 0, 'loottable_id': 0}
    row.update(extra)
    return row


def loot_row(item_id, name, npc_id, **extra):
    row = {'npc_id': npc_id, 'loottable_id': 500 + npc_id % 100, 'lootdrop_id': 700 + item_id, 'multiplier': 1,
           'probability': 100, 'droplimit': 0, 'mindrop': 0, 'ld_min': -1, 'ld_max': -1, 'ld_flags': None,
           'ld_flags_off': None, 'chance': 25.0, 'item_multiplier': 1, 'minlevel': 0, 'maxlevel': 255,
           'min_expansion': -1, 'max_expansion': -1, 'content_flags': None, 'content_flags_disabled': None,
           'id': item_id, 'name': name, 'icon': 500 + item_id, 'slots': 0, 'magic': 0, 'lore': '', 'nodrop': 1}
    row.update(extra)
    return row


ZONE_ROW = {'short_name': 'testzone', 'long_name': 'Test Zone', 'zoneidnumber': 901, 'expansion': 1,
            'safe_x': 1.5, 'safe_y': -2.25, 'safe_z': 3.0, 'zone_exp_multiplier': 0.85, 'hotzone': 0, 'canbind': 3,
            'cancombat': 1, 'canlevitate': 1, 'castoutdoor': 0, 'castdungeon': 1, 'min_level': 0, 'min_status': 0,
            'flag_needed': '', 'graveyard_id': 0, 'graveyard_time': 1}

GAME_DATA = {
    'FROM zone WHERE short_name': [ZONE_ROW],
    'CREATE_TIME AS created': [{'created': datetime.datetime(2026, 11, 18, 10, 0)}],
    'GROUP BY long_name HAVING': [],
    'WHERE long_name = %s AND short_name': [],
    'WHERE zp.target_zone_id': [{'short_name': 'otherside', 'long_name': 'Other Side'},
                                {'short_name': 'nextdoor', 'long_name': 'Next Door'}],
    'FROM zone_points zp LEFT JOIN zone': [
        {'id': 41, 'number': 1, 'x': -75.0, 'y': -105.0, 'z': 0.0, 'target_x': 5.0, 'target_y': 6.0,
         'target_z': 999999.0, 'target_zone_id': 902, 'min_expansion': -1, 'max_expansion': -1,
         'content_flags': None, 'content_flags_disabled': None, 'short_name': 'nextdoor', 'long_name': 'Next Door'},
        {'id': 42, 'number': 2, 'x': 0.0, 'y': 0.0, 'z': 0.0, 'target_x': 5.0, 'target_y': 6.0, 'target_z': 7.0,
         'target_zone_id': 902, 'min_expansion': 2, 'max_expansion': -1, 'content_flags': None,
         'content_flags_disabled': None, 'short_name': 'nextdoor', 'long_name': 'Next Door'},
    ],
    'FROM spawn2 s': [
        spawn_row(1, 90101, 'a_rat', chance=60, mintime=19, maxtime=6, loottable_id=801),
        spawn_row(1, 90102, 'Guard_Bob', chance=40, level=30, maxlevel=35, loottable_id=802),
        spawn_row(2, 90101, 'a_rat', x=100.0, y=200.0, min_expansion=2, variance=120, enabled=0, loottable_id=801),
        spawn_row(3, 90103, '#Merchant_Ann', merchant_id=777, min_expansion=3, max_expansion=-1),
        # a spawn point whose entries differ by era (spawnentry limits) and content flag
        spawn_row(4, 90104, 'a_bat', chance=12, se_min=0, se_max=2),
        spawn_row(4, 90105, 'a_sprout', chance=11, se_min=3, se_max=99),
        spawn_row(4, 90106, 'a_ghost', chance=20, se_flags='OldPlane_Hate_Sky'),
        # an invisible helper, alone at its spawn point
        spawn_row(5, 90107, 'Zone_Controller', race=127, respawntime=60),
    ],
    'JOIN loottable_entries': [
        loot_row(2, 'Rusty Sword', 90101, slots=8192),
        loot_row(1, 'Bone Chips', 90102, magic=1, lore='*Bone', nodrop=0),
        loot_row(1, 'Bone Chips', 90101, magic=1, lore='*Bone', nodrop=0,
                 content_flags_disabled='Sept2000'),
        loot_row(3, 'Old Medal', 90102, ld_min=1, ld_max=1),
    ],
    'FROM ground_spawns': [{'id': 7, 'max_x': 10.0, 'max_y': 20.0, 'max_z': 5.0, 'min_x': -10.0, 'min_y': 20.0,
                            'max_allowed': 2, 'comment': 'by the well', 'respawn_timer': 300000,
                            'min_expansion': -1, 'max_expansion': -1, 'content_flags': None,
                            'content_flags_disabled': None, 'item_id': 13073, 'name': 'Bone Chips', 'icon': 501}],
    'FROM fishing': [{'row_id': 3, 'id': 13019, 'name': 'Fresh Fish', 'icon': 1, 'skill_level': 0, 'chance': 50,
                      'min_expansion': -1, 'max_expansion': -1, 'content_flags': None,
                      'content_flags_disabled': None}],
    'FROM forage': [],
    'FROM merchantlist': [{'merchantid': 777, 'slot': 1, 'id': 3, 'name': 'Bread', 'icon': 2, 'min_expansion': -1,
                           'max_expansion': 2, 'content_flags': None, 'content_flags_disabled': None}],
    'FROM content_flags': [{'flag_name': 'OldPlane_Hate_Sky', 'enabled': 1,
                            'notes': 'Plane of Hate launched (November 3, 1999)'},
                           {'flag_name': 'Sept2000', 'enabled': 1, 'notes': 'Original Era VP loot'}],
}


class FakeCursor:
    """Answers build_zone_reference's queries from GAME_DATA, by a piece of each query's SQL."""

    def __init__(self, data):
        self.data, self.rows, self.description, self.queries = data, [], [], []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.queries.append(sql)
        for marker, rows in self.data.items():
            if marker in sql:
                self.rows = rows
                self.description = [(key,) for key in rows[0]] if rows else []
                return
        raise AssertionError(f'unexpected query: {sql}')

    def fetchall(self):
        return [tuple(row.values()) for row in self.rows]


def build(data=GAME_DATA, short_name='testzone'):
    cursor = FakeCursor(data)
    with mock.patch.object(reference, 'connections', {reference.GAME_DB: mock.Mock(cursor=lambda: cursor)}), \
            mock.patch.object(reference, 'read_map_labels', return_value=[{'label': 'Well', 'y': 1, 'x': 2, 'z': 3}]), \
            mock.patch.object(reference, 'zone_regions', return_value={'testzone': ('Antonica', 'Dungeons')}):
        return reference.build_zone_reference(short_name), cursor


# -- formatting and eras -----------------------------------------------------------------------------------------

class EraTests(SimpleTestCase):
    def test_expansion_range(self):
        self.assertEqual(reference.expansion_range(-1, -1), '')
        self.assertEqual(reference.expansion_range(0, 99), '')
        # min and max both include the expansion they name (content_filter_criteria.h)
        self.assertEqual(reference.expansion_range(1, -1), 'Kunark+')
        self.assertEqual(reference.expansion_range(-1, 2), 'through Velious')
        self.assertEqual(reference.expansion_range(1, 3), 'Kunark\u2013Luclin')
        self.assertEqual(reference.expansion_range(4, 4), 'Planes of Power only')
        self.assertEqual(reference.expansion_range(2.0, -1.0), 'Velious+')  # spawn2 columns can come as floats

    def test_era_sentences_for_the_hover(self):
        def sentence(low, high, verb):
            return reference.era_sentence(reference.row_era(low, high, None, None, ALL), verb)
        self.assertEqual(sentence(3, -1, 'Spawns'), 'Spawns from Luclin on')
        self.assertEqual(sentence(-1, 2, 'Drops'), 'Drops through Velious, not from Luclin on')
        self.assertEqual(sentence(1, 2, 'Sold'), 'Sold from Kunark through Velious, not from Luclin on')
        self.assertEqual(sentence(1, 1, 'Appears'), 'Appears in Kunark only')
        self.assertEqual(sentence(-1, 4, 'Spawns'), 'Spawns through Planes of Power, not with every expansion on')

    def test_eras_follow_content_filter_criteria(self):
        # ContentFilterCriteria: min <= current (or -1), max >= current (or -1), every expansion on comparing as 99
        self.assertEqual(reference.era_set(-1, -1), ALL)
        self.assertEqual(reference.era_set(1, 99), frozenset({1, 2, 3, 4, 99}))
        self.assertEqual(reference.era_set(1, 4), frozenset({1, 2, 3, 4}))  # not with every expansion on
        self.assertEqual(reference.era_set(-99, -99), frozenset())  # TAKP never loads it
        self.assertEqual(reference.era_set(99, 3), frozenset())
        self.assertEqual(reference.era_text(frozenset()), 'never')
        self.assertEqual(reference.era_text(frozenset({99})), 'only with every expansion on')

    def test_a_zone_opens_in_its_expansion(self):
        self.assertEqual(reference.zone_era_set(0), ALL)
        self.assertEqual(reference.zone_era_set(2), frozenset({2, 3, 4, 99}))
        self.assertEqual(reference.zone_era_set(99), frozenset({99}))
        velious = reference.zone_era_set(2)
        # A row without limits in a Velious zone is Velious onward, but only the zone's own era, so not its own
        plain = reference.row_era(-1, -1, None, None, velious)
        self.assertEqual((plain['text'], plain['own'], plain['narrows']), ('Velious+', False, False))
        limited = reference.row_era(0, 2, None, None, velious)
        self.assertEqual((limited['text'], limited['own'], limited['narrows']), ('Velious only', True, True))
        flagged = reference.row_era(-1, -1, 'X', None, velious)  # its own flag, but the zone's own eras
        self.assertEqual((flagged['own'], flagged['narrows']), (True, False))
        early = reference.row_era(0, 1, None, None, velious)
        self.assertTrue(early['text'].startswith('never (through Kunark'))

    def test_content_flags(self):
        era = reference.row_era(-1, -1, 'OldPlane_Hate_Sky', 'May1999, Sept2000', ALL)
        self.assertTrue(era['own'])
        self.assertEqual(era['conditions'], [{'on': ['OldPlane_Hate_Sky'], 'off': ['May1999', 'Sept2000']}])
        self.assertEqual(era['content_flags_disabled'], 'May1999,Sept2000')

    def test_union_keeps_flags_only_when_every_row_has_one(self):
        flagged = reference.row_era(-1, -1, 'X', None, ALL)
        plain = reference.row_era(1, 1, None, None, ALL)
        self.assertEqual(reference.union_era([flagged, plain], ALL)['conditions'], [])
        self.assertEqual(reference.union_era([flagged], ALL)['conditions'], [{'on': ['X'], 'off': []}])
        kunark = reference.union_era([plain], ALL)
        self.assertEqual((kunark['text'], kunark['own']), ('Kunark only', True))

    def test_parse_loc(self):
        self.assertEqual(reference.parse_loc('-912,873,-50'), (-912, 873, -50))
        self.assertEqual(reference.parse_loc('1.6, -2.4'), (2, -2, None))
        for bad in ('', 'a,b', '1', '1,2,3,4', 'nan,1', '1e9,1'):
            self.assertIsNone(reference.parse_loc(bad), bad)

    def test_durations(self):
        self.assertEqual(reference.duration(0), '')
        self.assertEqual(reference.duration(45), '45 s')
        self.assertEqual(reference.duration(400), '6 min 40 s')
        self.assertEqual(reference.duration(4320), '1 h 12 min')
        self.assertEqual(reference.respawn_text(1320, 240), '22 min ± 2 min')
        self.assertEqual(reference.respawn_text(1320, 0), '22 min')

    def test_item_flags(self):
        self.assertEqual(reference.item_flags(1, '*Lore', 0), 'MAGIC LORE NODROP')
        self.assertEqual(reference.item_flags(0, 'Plain', 1), '')

    def test_map_labels_are_in_loc_order_without_legends_or_repeats(self):
        lines = [
            'L -100.0, -100.0, 0.0, 100.0, 100.0, 0.0, 0, 0, 0',
            'P 72.4153, 108.1082, -35.9979, 255, 0, 0, 3, to_Trakanon`s_Teeth',
            'P 72.4, 108.1, -36, 255, 0, 0, 3, to_Trakanon`s_Teeth',  # the same label again
            'P 0.0, 3500.0, 0.0, 240, 0, 0, 2, Baron_Yosig',  # parked in the legend, off the map
            'P 1, 2, 3, 0, 0, 0, 2, Crates, barrels, and a door',
        ]
        labels = reference.parse_map_labels(lines)
        self.assertEqual(labels, [
            {'label': 'Crates, barrels, and a door', 'y': -2, 'x': -1, 'z': 3},
            {'label': "to Trakanon's Teeth", 'y': -108, 'x': -72, 'z': -36},
        ])


class OutlineTests(SimpleTestCase):
    def test_outline_is_one_path_in_the_files_coordinates(self):
        lines = ['L 10.4, 20.0, 0, 30.0, 20.0, 0, 0, 0, 0', 'L 30.0, 20.0, 0, 30.0, 60.0, 0, 0, 0, 0',
                 'P 1, 2, 3, 0, 0, 0, 2, label', 'L -5, -5, 1, -5, 0, 1, 0, 0, 0']
        outline = reference.outline_path(lines)
        self.assertEqual(outline['d'], 'M10 20L30 20L30 60M-5 -5L-5 0')  # a line that continues the last joins it
        self.assertEqual(outline['box'], (-5, -5, 35, 65))
        self.assertIsNone(reference.outline_path(['P 1, 2, 3, 0, 0, 0, 2, label']))

    def test_the_figure_holds_the_point(self):
        outline = {'d': 'M0 0L100 100', 'box': (0, 0, 100, 100)}
        figure = reference.loc_figure(outline, (-50, -20, 0))  # /loc y -50, x -20: at (20, 50) on the map
        self.assertEqual((figure['x'], figure['y']), (20, 50))
        self.assertEqual(figure['view_box'], '-4 -4 108 108')
        far = reference.loc_figure(outline, (-300, 0, None))  # off the map: the box widens to hold it
        self.assertEqual(far['view_box'], '-12 -12 124 324')


class TemplateTagTests(SimpleTestCase):
    def test_era_cell_and_note(self):
        from zones.templatetags.zone_tags import era_cell, era_note, loc_link
        kunark = reference.zone_era_set(1)
        default = reference.row_era(-1, -1, None, None, kunark)
        own = reference.row_era(3, -1, None, 'Sept2000', kunark)
        flag_only = reference.row_era(-1, -1, 'Sept2000', None, kunark)
        # a row there whenever the zone is has no label: the zone's expansion says so already
        self.assertEqual(era_cell(default), '')
        self.assertEqual(era_note(default), '')
        self.assertIn('<span class="zone-era-label" title="Loads from Luclin on">Luclin+</span>; while content flag '
                      '<a href="#flag-Sept2000"', era_note(own))
        self.assertIn('title="Spawns from Luclin on">Luclin+</span>', era_cell(own, 'Spawns'))
        # a flag's hover is TAKP's note, when the build gave it
        own['conditions'][0]['notes'] = {'Sept2000': 'Original Era VP loot'}
        self.assertIn('<a href="#flag-Sept2000" class="zone-flag" title="Original Era VP loot">', era_note(own))
        # a content flag alone, without repeating the zone's own era
        self.assertEqual(str(era_cell(flag_only)), '<span class="zone-era">with content flag <a href="#flag-Sept2000" '
                                                   'class="zone-flag">Sept2000</a></span>')
        self.assertEqual(str(loc_link((-912, 873, -50))),
                         '<a class="zone-loc" href="?loc=-912,873,-50#map" data-loc="-912,873,-50">-912, 873, -50</a>')
        self.assertEqual(loc_link(None), '')


# -- building ----------------------------------------------------------------------------------------------------

class BuildTests(SimpleTestCase):
    def setUp(self):
        self.data, self.cursor = build()

    def test_bulk_queries_not_one_per_row(self):
        self.assertLessEqual(len(self.cursor.queries), 14)

    def test_zone_facts_and_connections(self):
        self.assertEqual(self.data['zone']['long_name'], 'Test Zone')
        self.assertEqual(self.data['region'], ('Antonica', 'Dungeons'))
        self.assertEqual(self.data['zone_era_text'], 'Kunark+')
        self.assertEqual([z['short_name'] for z in self.data['adjacent']], ['nextdoor'])
        # A zone with a line in but none back is listed apart
        self.assertEqual([z['short_name'] for z in self.data['entered_from']], ['otherside'])
        first, second = self.data['exits']
        self.assertEqual(first['near'], (-105, -75))
        self.assertEqual(first['arrive'], (6, 5, None))  # 999999 keeps the player's own z
        self.assertIsNone(second['near'])  # 0, 0 is a placeholder
        self.assertEqual((first['era']['text'], first['era']['own']), ('Kunark+', False))  # the zone's own era
        self.assertEqual((second['era']['text'], second['era']['own']), ('Velious+', True))

    def test_every_npc_once_with_its_spawn_points_and_eras(self):
        npcs = {n['id']: n for n in self.data['npcs']}
        self.assertEqual(set(npcs), {90101, 90102, 90103, 90104, 90105, 90106, 90107})
        self.assertEqual(npcs[90101]['spawn_points'], 2)
        self.assertEqual(npcs[90101]['spawn2_ids'], [1, 2])
        self.assertFalse(npcs[90101]['era']['own'])  # one of its points has no limit beyond the zone's
        self.assertEqual(npcs[90102]['max_level'], 35)
        self.assertEqual(npcs[90103]['era']['text'], 'Luclin+')
        # spawnentry limits count (zone/spawngroup.cpp loads entries through ContentFilterCriteria)
        self.assertEqual(npcs[90104]['era']['text'], 'Kunark\u2013Velious')
        self.assertEqual(npcs[90105]['era']['text'], 'Luclin+')
        self.assertEqual([(c['on'], c['off']) for c in npcs[90106]['era']['conditions']], [(['OldPlane_Hate_Sky'], [])])
        self.assertTrue(npcs[90106]['era']['conditions'][0]['notes']['OldPlane_Hate_Sky'].startswith('Plane of Hate'))
        self.assertTrue(npcs[90107]['helper'])
        self.assertEqual(self.data['npc_levels'], (10, 35))  # the helper's level left out
        self.assertEqual(self.data['helper_npcs'], 1)

    def test_spawn_points(self):
        points = {p['id']: p for p in self.data['spawn_points']}
        first = points[1]
        self.assertEqual(first['loc'], (-21, 10, 3))
        self.assertEqual([(e['id'], e['chance']) for e in first['entries']], [(90101, 60), (90102, 40)])
        self.assertEqual(first['entries'][0]['hours'], '19:00–06:00')
        self.assertEqual(points[2]['respawn'], '6 min 40 s ± 1 min')
        self.assertEqual(points[2]['notes'], 'starts disabled')
        self.assertEqual(points[2]['era']['text'], 'Velious+')
        mixed = {e['id']: e for e in points[4]['entries']}
        self.assertEqual((mixed[90104]['era']['text'], mixed[90104]['era']['own']), ('Kunark\u2013Velious', True))
        self.assertEqual(mixed[90105]['era']['text'], 'Luclin+')
        self.assertTrue(points[5]['helper_only'])
        self.assertEqual(self.data['typical_respawn'], {'seconds': 400, 'text': '6 min 40 s', 'points': 4, 'of': 4})

    def test_items_with_every_npc_and_loot_entry(self):
        items = self.data['items']
        self.assertEqual([i['name'] for i in items], ['Bone Chips', 'Old Medal', 'Rusty Sword'])
        bone = items[0]
        self.assertEqual([n['id'] for n in bone['npcs']], [90101, 90102])
        self.assertEqual(bone['flags'], 'MAGIC LORE NODROP')
        rat = bone['npcs'][0]
        self.assertEqual(rat['era']['conditions'], [{'on': [], 'off': ['Sept2000'],
                                                       'notes': {'Sept2000': 'Original Era VP loot'}}])
        self.assertFalse(bone['npcs'][1]['era']['own'])
        medal = items[1]['npcs'][0]  # its lootdrop is Kunark only
        self.assertEqual((medal['era']['text'], medal['era']['own']), ('Kunark only', True))
        self.assertEqual(len(bone['paths']), 2)
        self.assertEqual(bone['paths'][0]['entry_era']['content_flags_disabled'], 'Sept2000')

    def test_ground_spawns_fishing_merchants_flags(self):
        (ground,) = self.data['ground_spawns']
        self.assertEqual((ground['y'], ground['x'], ground['respawn']), ([20], [-10, 10], '5 min'))
        self.assertEqual(ground['center'], (20, 0, 5))
        self.assertFalse(self.data['fishing'][0]['era']['own'])
        self.assertEqual(len(self.data['fishing_everywhere']), 4)
        (merchant,) = self.data['merchants']
        self.assertEqual(merchant['id'], 90103)  # the NPC, not its merchant list id
        self.assertEqual(merchant['locations'][0]['loc'], (-21, 10, 3))
        self.assertEqual(merchant['inventory'][0]['era']['text'], 'Kunark\u2013Velious')
        self.assertEqual([f['name'] for f in self.data['content_flags']], ['OldPlane_Hate_Sky', 'Sept2000'])
        self.assertEqual(self.data['content_flags'][0]['notes'], 'Plane of Hate launched (November 3, 1999)')

    def test_helpers_hidden_but_kept(self):
        shown = reference.without_helpers(self.data)
        self.assertNotIn(90107, [n['id'] for n in shown['npcs']])
        self.assertNotIn(5, [p['id'] for p in shown['spawn_points']])
        self.assertIn(90107, [n['id'] for n in self.data['npcs']])  # the cached data still has it

    def test_unknown_zone(self):
        data, _ = build(dict(GAME_DATA, **{'FROM zone WHERE short_name': []}))
        self.assertIsNone(data)

    def test_scripted_exits_when_no_zone_lines(self):
        data = dict(GAME_DATA, **{'FROM zone_points zp LEFT JOIN zone': [],
                                  'FROM zone WHERE short_name': [dict(ZONE_ROW, short_name='oot')]})
        built, _ = build(data, 'oot')
        self.assertEqual([z['short_name'] for z in built['adjacent']], ['freporte', 'butcher'])
        self.assertTrue(built['adjacent'][0]['scripted'])

    def test_regions_come_from_the_zone_index(self):
        reference._regions.clear()
        regions = reference.zone_regions()
        self.assertEqual(regions['commons'], ('Antonica', 'Outdoors'))
        self.assertEqual(regions['hateplane'][0], 'Planes')


# -- ZEM ---------------------------------------------------------------------------------------------------------

class ZemTests(SimpleTestCase):
    def zone(self, zone_id, table, expansion=0):
        return {'zoneidnumber': zone_id, 'zone_exp_multiplier': table, 'expansion': expansion}

    def test_befallen_by_era(self):
        # exp.cpp: base 80 (lines 53-95), Velious 90 (97-123), Luclin 115, "Not confirmed" (125-141)
        result = zem.takp_zem(self.zone(36, 1.60))
        self.assertEqual(result['table'], Decimal('1.60'))
        self.assertEqual([e['value'] for e in result['eras']],
                         [Decimal('0.80'), Decimal('0.80'), Decimal('0.90'), Decimal('1.15')])
        self.assertEqual([e['unconfirmed'] for e in result['eras']], [False, False, False, True])
        self.assertTrue(result['differs'])
        self.assertTrue(result['unconfirmed'])

    def test_lake_of_ill_omen_and_paludal(self):
        lake = zem.takp_zem(self.zone(85, 0.60, expansion=1))
        self.assertEqual([e['value'] for e in lake['eras']][1:], [Decimal('1.00'), Decimal('0.75'), Decimal('0.75')])
        self.assertFalse(lake['eras'][0]['open'])  # a Kunark zone in Classic
        paludal = zem.takp_zem(self.zone(156, 1.60, expansion=3))
        luclin = paludal['eras'][3]
        self.assertEqual((luclin['value'], luclin['unconfirmed'], luclin['open']), (Decimal('1.15'), True, True))
        self.assertFalse(any(e['open'] for e in paludal['eras'][:3]))

    def test_unlisted_zone_uses_the_table(self):
        result = zem.takp_zem(self.zone(89, 0.85, expansion=1))
        self.assertFalse(result['listed'])
        self.assertFalse(result['differs'])
        self.assertEqual(zem.table_value(-1), Decimal('0.75'))  # a negative value means 75 (exp.cpp line 47)

    def test_recorded_values_need_a_source_and_dates(self):
        value = ZoneExperienceModifier(zone_short_name='befallen', server='P99', value=Decimal('0.80'),
                                       kind='hot_zone', source=' ')
        with self.assertRaises(ValidationError) as caught:
            value.clean()
        self.assertEqual(set(caught.exception.message_dict), {'source', 'start_date'})
        value.source, value.start_date = 'A patch message', datetime.date(2001, 5, 1)
        value.end_date = datetime.date(2001, 4, 1)
        with self.assertRaises(ValidationError):
            value.clean()


# -- the zone guide ------------------------------------------------------------------------------------------------

COPY = importlib.import_module('zones.migrations.0006_copy_zone_pages')
P99 = importlib.import_module('zones.migrations.0007_guide_placements_p99')


class GuideTests(SimpleTestCase):
    PAGE = {'id': 90, 'short_name': 'sebilis', 'level_of_monsters': '48-60', 'types_of_monsters': None,
            'description': '<p>Old\r\nstones — é</p>', 'travel_to_from': '', 'map': '<div class="col">x</div>',
            'dangers': ' ', 'benefits': 'None', 'history_lore': '<h5>Camps</h5>\n<ul><li>"NG"</li></ul>'}

    def test_copy_is_byte_for_byte_and_skips_only_empty_fields(self):
        rows = COPY.guide_rows(self.PAGE)
        copied = {values['migrated_from'].rsplit(':', 1)[1]: (kind, values) for kind, values in rows}
        self.assertEqual(set(copied), {'level_of_monsters', 'description', 'map', 'dangers', 'benefits',
                                       'history_lore'})
        for field, (kind, values) in copied.items():
            text = values['value'] if kind == 'fact' else values['body']
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),
                             hashlib.sha256(self.PAGE[field].encode()).hexdigest(), field)
        self.assertEqual(copied['level_of_monsters'][1]['label'], 'Level of monsters')
        self.assertEqual(copied['map'][1]['placement'], 'maps')
        self.assertTrue(copied['map'][1]['columns'])
        self.assertEqual(copied['history_lore'][1]['placement'], 'lore')
        self.assertEqual(copied['history_lore'][1]['anchor'], 'guide-lore')

    def test_sections_move_under_the_p99_headings(self):
        # migration 0007: only the placement changes, by the ZonePage field the text was copied from
        self.assertEqual(P99.hunting_placement('zonepage:90:dangers'), 'dangers')
        self.assertEqual(P99.hunting_placement('zonepage:90:benefits'), 'benefits')
        self.assertEqual(P99.hunting_placement(''), 'camps')  # a section an editor wrote
        self.assertEqual(P99.FORWARD, {'maps': 'map', 'information': 'travel'})
        for new, old in P99.BACKWARD.items():
            self.assertIn(old, {'maps', 'information', 'hunting'})
        self.assertEqual([p for p, _ in P99.PLACEMENTS_AFTER], [p for p, _ in GUIDE_PLACEMENTS])

    def test_placeholders_do_not_show(self):
        for text in (None, '', '  ', 'None', ' None\n'):
            self.assertTrue(is_placeholder(text), repr(text))
        self.assertFalse(is_placeholder('None of the above'))
        self.assertFalse(ZoneFact(label='Level', value='None').shows)

    def test_section_anchors(self):
        section = ZoneSection(placement='camps', heading='Camps & Keys', body='x')
        self.assertEqual(section.default_anchor(), 'guide-camps-keys')
        self.assertEqual(ZoneSection(placement='lore', heading='', body='x').default_anchor(), 'guide-lore')
        for taken in ('npcs', 'spawn-12', 'changes'):
            with self.assertRaises(ValidationError):
                ZoneSection(placement='lore', anchor=taken, body='x').clean()
        ZoneSection(placement='lore', anchor='local-color', body='x').clean()

    def test_headings_report_reads_embedded_headings(self):
        self.assertEqual(zone_guide_headings.headings('<h5>Camps</h5><p>x</p><H6 class="a">The <b>Keys</b></H6>'),
                         [(5, 'Camps'), (6, 'The Keys')])


# -- caching -------------------------------------------------------------------------------------------------------

@override_settings(CACHES=LOCMEM)
class CacheTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.builds = []
        self.stamp = 'a'
        patches = [
            mock.patch.object(reference, 'build_zone_reference', side_effect=self.fake_build),
            mock.patch.object(reference, 'game_tables_stamp', side_effect=lambda: self.stamp),
            mock.patch.object(reference, 'map_files_stamp', return_value='m'),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def fake_build(self, short_name):
        self.builds.append(short_name)
        return None if short_name == 'nowhere' else {'short_name': short_name, 'n': len(self.builds)}

    def test_built_once_then_cached(self):
        first = reference.get_zone_reference('testzone')
        second = reference.get_zone_reference('testzone')
        self.assertEqual(first, second)
        self.assertEqual(self.builds, ['testzone'])
        self.assertIn('cache_key', first)

    def test_changed_game_tables_build_again(self):
        reference.get_zone_reference('testzone')
        self.stamp = 'b'  # e.g. a TAKP release loaded: the tables' CREATE_TIME changed
        self.assertEqual(reference.get_zone_reference('testzone')['n'], 2)

    def test_a_cleared_cache_builds_again(self):
        reference.get_zone_reference('testzone')
        cache.clear()  # what load_takp_release does
        reference.get_zone_reference('testzone')
        self.assertEqual(len(self.builds), 2)

    def test_unknown_zone_is_none_and_cached(self):
        self.assertIsNone(reference.get_zone_reference('nowhere'))
        self.assertIsNone(reference.get_zone_reference('nowhere'))
        self.assertEqual(self.builds, ['nowhere'])


@override_settings(CACHES=LOCMEM)
class StampTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def stamp_with(self, tables):
        cursor = mock.MagicMock()
        cursor.__enter__.return_value = cursor
        cursor.fetchall.return_value = tables
        with mock.patch.object(reference, 'connections', {reference.GAME_DB: mock.Mock(cursor=lambda: cursor)}):
            return reference.game_tables_stamp()

    def test_stamp_follows_the_tables_and_the_generation(self):
        created = datetime.datetime(2026, 11, 18)
        first = self.stamp_with([('zone', created, None)])
        self.assertEqual(self.stamp_with([('zone', created, datetime.datetime(2027, 1, 1))]), first)  # cached
        cache.delete(reference.STAMP_KEY)
        self.assertNotEqual(self.stamp_with([('zone', created, datetime.datetime(2027, 1, 1))]), first)
        before = self.stamp_with([('zone', created, None)])
        reference.new_generation()
        self.assertNotEqual(self.stamp_with([('zone', created, None)]), before)

    def test_refresh_command_starts_a_new_generation(self):
        call_command('refresh_zone_pages', stdout=mock.Mock())
        self.assertEqual(cache.get(reference.GENERATION_KEY), 1)


# -- the page and its data files ------------------------------------------------------------------------------------

def fake_patch(slug, title, day=datetime.date(2001, 5, 2), patch_id=7):
    return SimpleNamespace(id=patch_id, slug=slug, title=title,
                           patch_date=datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc),
                           get_absolute_url=lambda: f'/patch/view/{slug}')


def history_entry(slug, title, notes, day=datetime.date(2001, 5, 2), patch_id=7):
    """A ZonePatchHistory row as the template reads it (no database)."""
    patch = fake_patch(slug, title, day, patch_id)
    return SimpleNamespace(id=patch_id, patch_id=patch_id, patch=patch, notes=notes,
                           get_role_display=lambda: 'Updated')


def citation(patch=None, text='', url=''):
    """A ZoneCitation as the view reads it (no database)."""
    return SimpleNamespace(patch_id=patch.id if patch else None, patch=patch, text=text, url=url)


def change(change_id, summary, when_date=None, when_expansion=None, citations=(), order=0):
    """A ZoneChange as the view reads it (no database)."""
    return SimpleNamespace(id=change_id, summary=summary, when_date=when_date, when_expansion=when_expansion,
                           order=order, citations=SimpleNamespace(all=lambda: list(citations)))


def quest(quest_id, name, starting_zone, npc_ids, rewards=(), uses=()):
    npcs = [SimpleNamespace(npc_id=i, name=f'npc_{i}') for i in npc_ids]
    reward_items = [SimpleNamespace(item_id=item_id, item_name=item_name, quantity=quantity)
                    for item_id, item_name, quantity in rewards]
    return SimpleNamespace(id=quest_id, name=name, starting_zone=starting_zone, starting_npc_id=0,
                           starting_npc_name=None, status='published', minimum_level=10, maximum_level=-1,
                           expansion_introduced=1, is_repeatable=True, get_starting_zone_display=lambda: 'Elsewhere',
                           related_npcs=SimpleNamespace(all=lambda: npcs),
                           reward_items=reward_items,
                           used_items=[SimpleNamespace(item_id=item_id, name=item_name) for item_id, item_name in uses])


@override_settings(CACHES=LOCMEM, WIKI_ZONE_URL='https://wiki.example.com/zones/{short_name}',
                   SITE_URL='https://archive.example.org/')
class ViewTests(SimpleTestCase):
    """The page with its game data from build() and its site records stubbed (the tests run without a database)."""

    def setUp(self):
        cache.clear()
        self.data, _ = build()
        self.data['cache_key'] = 'zones:test:key'
        self.guide = None
        self.history = []
        self.quests = []
        self.zems = []
        self.release = None
        history_manager = mock.Mock()
        history_manager.filter.return_value.select_related.return_value.order_by.side_effect = \
            lambda *a: self.history
        guide_manager = mock.Mock()
        guide_manager.filter.side_effect = lambda **kw: mock.Mock(
            prefetch_related=lambda *a: mock.Mock(first=lambda: self.guide))
        zem_manager = mock.Mock()
        zem_manager.filter.side_effect = lambda **kw: self.zems
        patches = [
            mock.patch('zones.views.get_zone_reference', side_effect=lambda s: self.data if s == 'testzone' else None),
            mock.patch('zones.views.canonical_short_name',
                       side_effect=lambda s: 'testzone' if s.lower() == 'testzone' else None),
            mock.patch('zones.views.ZoneGuide', mock.Mock(objects=guide_manager)),
            mock.patch('zones.views.ZonePatchHistory', mock.Mock(objects=history_manager)),
            mock.patch('zones.views.ZoneExperienceModifier', mock.Mock(objects=zem_manager)),
            mock.patch('zones.views.zone_quests_for', side_effect=lambda *a, **kw: self.quests),
            mock.patch('zones.views.GameDataRelease.latest_recorded', side_effect=lambda: self.release),
            # patch.middleware looks up moved addresses on a 404
            mock.patch('patch.models.PathRedirect', mock.Mock(objects=mock.Mock(
                filter=lambda **kw: mock.Mock(first=lambda: None)))),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def get(self, path='/zones/view/testzone'):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def set_guide(self, sections=(), facts=(), changes=()):
        self.guide = SimpleNamespace(sections=SimpleNamespace(all=lambda: list(sections)),
                                     facts=SimpleNamespace(all=lambda: list(facts)),
                                     changes=SimpleNamespace(all=lambda: list(changes)))

    def test_p99_order_with_the_game_data_as_tabs(self):
        html = self.get()
        document = html[html.index('<article'):html.index('</article>')]
        self.assertNotIn('data-bs-toggle', document)  # the navbar's menus use it; the page's tabs are its own
        self.assertNotIn('role="tab', document)  # the tabs are made by zone-reference.js; without it, one after another
        # Sections in the P99 wiki's order, the site's own after; parts of "What's in this zone?" are its tabs
        order = ['id="facts"', 'id="overview"', 'id="contents"', 'id="maps"', 'id="travel"', 'id="whats-in-this-zone"',
                 'id="npcs"', 'id="spawn-points"', 'id="items"', 'id="ground-spawns"', 'id="fishing-foraging"',
                 'id="merchants"', 'id="changes"']
        positions = [document.index(marker) for marker in order]
        self.assertEqual(positions, sorted(positions))
        for anchor in ('maps', 'travel', 'whats-in-this-zone', 'changes'):
            self.assertIn(f'href="#{anchor}"', html)  # in the contents
        self.assertIn('<h2 id="maps-title">Map</h2>', html)
        self.assertIn('<h2 id="travel-title">Traveling To and From</h2>', html)
        self.assertIn("<h2 id=\"whats-in-this-zone-title\">What's in this zone?</h2>", html.replace('&#x27;', "'"))
        self.assertEqual(document.count('class="zone-panel"'), 6)
        self.assertIn('<h3 id="npcs-title" class="zone-panel-title">NPCs</h3>', html)
        # No "Zone information" section, no way back to the contents after each heading: a Back to top button
        self.assertNotIn('id="information"', html)
        self.assertNotIn('Contents ↑', html)
        self.assertEqual(document.count('class="back-to-top"'), 1)
        # Sections without data (no guide text, no quests) are left out
        for anchor in ('camps', 'dangers', 'benefits', 'lore', 'quests'):
            self.assertNotIn(f'id="{anchor}"', html)
            self.assertNotIn(f'href="#{anchor}"', html)

    def test_empty_fact_is_not_shown(self):
        self.set_guide(facts=[ZoneFact(label='Notable NPCs', value=''),
                              ZoneFact(label='Unique Items', value='Mask of Tinkering')])
        html = self.get()
        box = html[html.index('id="facts"'):html.index('id="overview"')]
        self.assertNotIn('Notable NPCs', box)
        self.assertIn('<dt>Unique Items</dt><dd>Mask of Tinkering', box)

    def test_facts_box(self):
        html = self.get()
        box = html[html.index('id="facts"'):html.index('id="overview"')]
        self.assertNotIn('NPC levels', box)  # removed: it counted guards and merchants, not the zone's monsters
        for text in ('<dt>Expansion</dt>', 'Kunark', '<dt>Typical respawn</dt>', '6 min 40 s',
                     '<dt>Adjacent zones</dt>', 'Next Door', '<dt>Name in /who</dt><dd>testzone</dd>',
                     '<dt>Zone ID</dt><dd>901</dd>',
                     '<dt>Succor/Evacuate</dt>', '<dt>ZEM</dt>'):
            self.assertIn(text, box)
        self.assertIn('href="?loc=-2,2,3#map"', box)  # the succor point opens its small map
        # ZEM: the value, a link to the ZEM page, and nothing of its source
        self.assertIn('<a href="/zones/zem#testzone">0.85</a>', box)
        for text in ('exp.cpp', 'commit', 'Expansion:UseExperienceExpansionSetting', 'TAKP'):
            self.assertNotIn(text, box)
        # The zone's rules as short flags, in a labelled row like the other facts
        self.assertIn('<dt>Rules</dt><dd><ul class="zone-rules">', box)
        rules = box[box.index('class="zone-rules"'):]
        for flag in ('Casters can Bind (others in bind areas)', 'Indoor', 'Levitate'):
            self.assertIn(f'>{flag}</li>', rules)
        self.assertNotIn('No combat', rules)
        self.assertNotIn('Graveyard', box)  # the zone has none

    def test_rules_as_flags(self):
        from zones.views import zone_rules
        zone = dict(ZONE_ROW, canbind=2, castoutdoor=1, canlevitate=0, cancombat=0, hotzone=1, min_level=46,
                    flag_needed='5', min_status=80)
        self.assertEqual([flag for flag, _ in zone_rules(zone)],
                         ['Anyone can Bind', 'Outdoor', 'No levitation', 'No combat', 'Hot zone', 'Level 46+ to enter',
                          'Zone flag needed', 'Staff only'])
        self.assertEqual(zone_rules(dict(ZONE_ROW, canbind=0))[0][0], 'No binding')

    def test_zem_of_a_zone_listed_by_era(self):
        from zones.views import zone_zem
        befallen = {'zoneidnumber': 36, 'expansion': 0, 'zone_exp_multiplier': 1.6}
        self.assertEqual(zone_zem(befallen), {'value': Decimal('0.80'), 'varies': True})  # Classic's, then others
        self.assertEqual(zone_zem(ZONE_ROW), {'value': Decimal('0.85'), 'varies': False})

    def test_recorded_zems_of_other_servers_stay_on_the_zem_page(self):
        self.zems = [ZoneExperienceModifier(zone_short_name='testzone', server='P99', value=Decimal('0.90'),
                                            kind='hot_zone', start_date=datetime.date(2001, 5, 1),
                                            source='A test source')]
        html = self.get()
        self.assertNotIn('P99: <strong>0.90</strong>', html)
        self.assertNotIn('A test source', html)

    def test_rows_have_permanent_anchors_and_map_links(self):
        html = self.get()
        for anchor in ('npc-90101', 'spawn-1', 'item-1', 'ground-7', 'merchant-90103', 'exit-41', 'fishing-3',
                       'flag-OldPlane_Hate_Sky'):
            self.assertIn(f'id="{anchor}"', html)
        self.assertIn('<a class="zone-loc" href="?loc=-21,10,3#map" data-loc="-21,10,3">-21, 10, 3</a>', html)
        # no map files, so no pin after an NPC's name: there is no map to show its spawn points on
        self.assertNotIn('class="zone-spawns"', html)
        self.assertIn('data-box="20,-10,20,10"', html)  # a ground spawn's area
        self.assertIn('href="/zones/view/nextdoor?loc=6,5,7#map"', html)  # arrival point, on the next zone's map
        self.assertIn('data-npcs="90104 90105 90106"', html)

    def test_a_pin_after_each_npc_in_a_zone_with_a_map(self):
        # each NPC with spawn points has a pin that shows them on a small map, with a permanent ?npc= address
        from common.templatetags import static_paths
        with mock.patch.object(static_paths.finders, 'find', return_value='/maps/testzone.txt'), \
                mock.patch.object(static_paths, 'static', side_effect=lambda path: '/static/' + path):
            html = self.get()
        self.assertIn('<a href="?npc=90101#map" class="zone-spawns" data-npc="90101"', html)
        self.assertIn('<i class="fas fa-map-marker-alt" aria-hidden="true"></i>', html)

    def test_eras_weights_and_flags(self):
        html = self.get()
        self.assertIn('NPCs (weight)', html)
        self.assertIn('a bat</a> (12) <span class="zone-era">(<span class="zone-era-label" title="Spawns from Kunark through Velious, not from Luclin on">Kunark\u2013Velious</span>)</span>', html)
        self.assertIn('with content flag <a href="#flag-OldPlane_Hate_Sky" class="zone-flag" title="Plane of Hate launched',
                      html)
        self.assertNotIn('Kunark+', html)  # the zone's own era is not repeated on its rows
        # a zone line from Velious on
        self.assertIn('<span class="zone-era"><span class="zone-era-label" title="Leads there from Velious on">Velious+'
                      '</span></span>', html)
        self.assertIn('<blockquote class="zone-quote">Plane of Hate launched (November 3, 1999)', html)
        self.assertNotIn('%)', html[html.index('id="spawn-points"'):html.index('id="items"')])

    def test_values_the_server_does_not_use_are_only_in_the_downloads(self):
        html = self.get()
        self.assertNotIn("TAKP's server doesn't use it", html)
        self.assertNotIn('Dungeon-only', html)
        self.assertNotIn('Chance in table', html)
        fishing = html[html.index('id="fishing"'):html.index('id="merchants"')]
        self.assertNotIn('<td class="num">50</td>', fishing)  # the fishing row's stored chance
        _, rows = self.read_csv('fishing')
        self.assertEqual(rows[0]['chance_stored_unused'], '50')
        payload = self.client.get('/zones/view/testzone.json').json()
        self.assertEqual(payload['zone']['castdungeon'], 1)

    def test_helper_npcs_hidden_unless_asked(self):
        html = self.get()
        self.assertNotIn('id="npc-90107"', html)
        self.assertIn('href="?helpers=1#npcs">Show</a>', html)
        html = self.get('/zones/view/testzone?helpers=1')
        self.assertIn('id="npc-90107"', html)
        self.assertIn('#npcs">Hide</a>', html)
        self.assertIn('title="An invisible helper NPC, not a monster">helper</span>', html)

    def test_long_dropper_lists_fold(self):
        item = self.data['items'][0]
        item['npcs'] = [dict(item['npcs'][0], id=90200 + i, name=f'rat_{i}') for i in range(11)]
        html = self.get()
        self.assertIn('<details class="zone-more"><summary>and 3 more</summary>', html)
        self.assertIn('rat 10', html)  # folded, not dropped

    def test_deep_links_mark_the_map(self):
        html = self.get('/zones/view/testzone?loc=-912,873,-50')
        self.assertIn('Marked on the map: /loc -912, 873, -50', html)
        marks = json.loads(html.split('id="map-marks" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(marks['points'], [{'y': -912, 'x': 873, 'z': -50}])
        self.assertNotIn('outline', marks)
        self.assertNotIn('zone-locmap-page', html)  # the test zone has no map files: no small map
        # With map files, the page draws the point on the zone's outline itself, for readers without JavaScript
        outline = {'d': 'M0 0L1000 1000', 'box': (0, 0, 1000, 1000)}
        with mock.patch('zones.views.map_outline', return_value=outline):
            html = self.get('/zones/view/testzone?loc=-500,-100,3')
        figure = html[html.index('<figure class="zone-locmap zone-locmap-page">'):]
        figure = figure[:figure.index('</figure>')]
        self.assertIn('<path class="zone-locmap-outline" d="M0 0L1000 1000"', figure)
        self.assertIn('transform="translate(100 500)"', figure)  # one X, at (-x, -y)
        self.assertEqual(figure.count('<g class="zone-locmap-x"'), 1)
        self.assertIn('<figcaption>/loc -500, -100, 3</figcaption>', figure)
        self.assertLess(html.index('id="map"'), html.index('zone-locmap-page'))  # #map opens at it
        html = self.get('/zones/view/testzone?npc=90101')
        self.assertIn('the 2 spawn points of a rat', html)
        self.assertNotIn('id="map-marks"', self.get('/zones/view/testzone?loc=nonsense'))

    def test_other_spellings_redirect_permanently(self):
        response = self.client.get('/zones/view/TestZone?loc=1,2')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], '/zones/view/testzone?loc=1,2')
        self.assertEqual(self.client.get('/zones/view/TESTZONE.json')['Location'], '/zones/view/testzone.json')
        self.assertEqual(self.client.get('/zones/view/nowhere').status_code, 404)

    def test_canonical_address_from_site_url(self):
        html = self.get()
        self.assertIn('<link rel="canonical" href="https://archive.example.org/zones/view/testzone">', html)
        self.assertIn('class="print-only zone-print-source">https://archive.example.org/zones/view/testzone', html)

    def test_guide_sections_under_their_headings(self):
        self.set_guide(
            sections=[ZoneSection(placement='overview', heading='', anchor='guide-overview', body='<p>Old stones.</p>'),
                      ZoneSection(placement='camps', heading='The NG', anchor='guide-the-ng', body='<ul><li>NG</li></ul>'),
                      ZoneSection(placement='dangers', heading='Dangers', anchor='guide-dangers', body='<p>Trains.</p>'),
                      ZoneSection(placement='travel', heading='Travel to and from', anchor='guide-travel-to-and-from',
                                  body='<p>Through the tunnel.</p>'),
                      ZoneSection(placement='map', heading='Annotated map', anchor='guide-annotated-map',
                                  body='<div class="col">1. Entry</div>', columns=True),
                      ZoneSection(placement='changes', heading='The revamp', anchor='guide-the-revamp',
                                  body='<p>Changed.</p>', source='A patch message'),
                      ZoneSection(placement='lore', heading='', anchor='guide-lore', body='None')],
            facts=[ZoneFact(label='Level of monsters', value='48-60'), ZoneFact(label='Types', value='None')])
        html = self.get()
        self.assertIn('<div class="zone-guide-section" id="guide-overview">', html)
        self.assertLess(html.index('id="guide-overview"'), html.index('id="contents"'))  # the text under the title
        for anchor, heading in (('camps', 'Camps'), ('dangers', 'Dangers'), ('travel', 'Traveling To and From')):
            self.assertIn(f'<h2 id="{anchor}-title">{heading}</h2>', html)
            self.assertIn(f'href="#{anchor}"', html)
        self.assertIn('<div class="zone-guide-section" id="guide-the-ng">\n        <h3>The NG</h3>', html)
        # a section's own heading that only repeats the standard heading isn't shown twice (its text is unchanged)
        self.assertNotIn('<h3>Dangers</h3>', html)
        self.assertNotIn('<h3>Travel to and from</h3>', html)
        self.assertIn('<h3>Annotated map</h3>', html)
        self.assertIn('Source: A patch message', html)
        self.assertNotIn('id="lore"', html)  # its only section says "None"
        # Guide text and facts show plainly, without labels saying where they come from
        self.assertIn('<dt>Level of monsters</dt><dd>48-60</dd>', html)
        self.assertNotIn('<dt>Types</dt>', html)
        for label in ('zone-tag">guide', 'Zone guide · editorial text', 'except the facts marked', 'zone-editorial'):
            self.assertNotIn(label, html)
        self.assertIn('https://wiki.example.com/zones/testzone', html)

    @override_settings(WIKI_ZONE_URL='')
    def test_no_wiki_link_unless_configured(self):
        self.assertNotIn('on the wiki', self.get())

    def test_quests_split_with_only_this_zones_npcs(self):
        self.quests = [quest(1, 'Rat Problem', 'testzone', [90101, 55555], [(1001, 'Rat Whisker Ring', 1)]),
                       quest(2, 'Long Journey', 'elsewhere', [90102, 66666],
                             [(1002, 'Traveler Boots', 1), (1003, 'Ration', 5)])]
        for q in self.quests:
            q.npcs_here = None
        html = self.get()
        self.assertIn('id="quests-starting"', html)
        self.assertIn('id="quests-involving"', html)
        starting = html[html.index('id="quests-starting"'):html.index('id="quests-involving"')]
        self.assertIn('Rat Problem', starting)
        self.assertIn('href="#npc-90101"', starting)
        self.assertNotIn('55555', starting)
        self.assertIn('<a href="/items/view/1001">Rat Whisker Ring</a>', starting)  # its reward items
        involving = html[html.index('id="quests-involving"'):html.index('</table>', html.index('id="quests-involving"'))]
        self.assertIn('href="/zones/view/elsewhere">Elsewhere</a>', involving)
        self.assertNotIn('66666', involving)
        self.assertIn('<a href="/items/view/1002">Traveler Boots</a>, <a href="/items/view/1003">Ration</a> '
                      '<span class="zone-aside">×5</span>', involving)

    def test_quests_are_the_last_tab_of_whats_in_this_zone(self):
        self.quests = [quest(1, 'Rat Problem', 'testzone', [90101])]
        for q in self.quests:
            q.npcs_here = []
        html = self.get()
        document = html[html.index('<article'):html.index('</article>')]
        section = document[document.index('id="whats-in-this-zone"'):document.index('id="changes"')]
        # a part of "What's in this zone?" after Merchants, with its own permanent anchor and its two tables' anchors
        self.assertLess(section.index('id="merchants"'), section.index('<section id="quests" class="zone-panel"'))
        self.assertIn('<h3 id="quests-title" class="zone-panel-title">Quests</h3>', section)
        self.assertIn('id="quests-starting"', section)
        self.assertEqual(document.count('class="zone-panel"'), 7)
        # not a section of its own: not in the contents, nor in the sidebar's "On this page"
        self.assertNotIn('href="#quests"', html)
        self.assertNotIn('id="quests" class="zone-section"', html)

    def test_quests_csv_has_reward_items(self):
        self.quests = [quest(2, 'Long Journey', 'elsewhere', [90102], [(1002, 'Traveler Boots', 1),
                                                                        (1003, 'Ration', 5)])]
        _, rows = self.read_csv('quests')
        self.assertEqual((rows[0]['reward_item_ids'], rows[0]['reward_items']),
                         ('1002 1003', 'Traveler Boots; Ration x5'))
        payload = self.client.get('/zones/view/testzone.json').json()
        self.assertEqual(payload['tables']['quests'][0]['reward_item_ids'], '1002 1003')

    def test_quest_rows_show_rewards_and_uses(self):
        self.quests = [quest(3, 'Bone Chips', 'testzone', [], [(1002, 'Traveler Boots', 1)], [(13073, 'Bone Chips')])]
        html = self.get()
        row = html[html.index('id="quest-3"'):]
        row = row[:row.index('</tr>')]
        self.assertIn('Rewards:</span> <a href="/items/view/1002">Traveler Boots</a>', row)
        self.assertIn('Uses:</span> <a href="/items/view/13073">Bone Chips</a>', row)
        _, rows = self.read_csv('quests')
        self.assertEqual((rows[0]['used_item_ids'], rows[0]['used_items']), ('13073', 'Bone Chips'))

    def test_patch_history_in_how_this_zone_changed(self):
        self.history = [history_entry('test-zone-patch', 'Test zone patch', 'Rats added.')]
        html = self.get()
        changes = html[html.index('id="changes"'):]
        # a linked patch message is an entry of its own, dated by it and cited to it
        self.assertIn('<li id="change-patch-7">', changes)
        self.assertIn('May 2, 2001', changes)
        self.assertIn('<sup class="zone-cite"><a href="/patch/view/test-zone-patch" title="May 2, 2001: Test zone patch">'
                      '[1]</a></sup>', changes)
        self.assertIn('Rats added.', changes)
        self.assertIn('<li id="changes-source-1" value="1"><a href="/patch/view/test-zone-patch">', changes)

    def test_change_entries_oldest_first_with_numbered_citations(self):
        cited = fake_patch('velious-patch', 'Velious patch', datetime.date(2001, 2, 6), patch_id=9)
        self.set_guide(changes=[
            change(1, 'The bridge was rebuilt.', when_date=datetime.date(2001, 2, 6),
                   citations=[citation(cited), citation(text='A guide, p. 12', url='https://example.com/guide')]),
            change(2, 'Guards were added.', when_expansion=1, citations=[citation(text='A forum post')]),
        ])
        # the editor cited this message already: not listed twice
        self.history = [history_entry('velious-patch', 'Velious patch', '', datetime.date(2001, 2, 6), patch_id=9),
                        history_entry('later-patch', 'Later patch', '', datetime.date(2002, 1, 1), patch_id=10)]
        html = self.get()
        changes = html[html.index('id="changes"'):]
        order = ['Guards were added.', 'The bridge was rebuilt.', 'Later patch']  # Kunark (2000) first
        self.assertEqual([changes.index(t) for t in order], sorted(changes.index(t) for t in order))
        self.assertEqual(changes.count('<li id="change-'), 3)
        self.assertIn('Kunark</span>', changes)
        self.assertIn('title="A forum post">[1]</a>', changes)  # no link: it goes to its note in the list
        self.assertIn('href="#changes-source-1"', changes)
        self.assertIn('<a href="/patch/view/velious-patch" title="Feb 6, 2001: Velious patch">[2]</a>', changes)
        self.assertIn('<a href="https://example.com/guide" title="A guide, p. 12">[3]</a>', changes)
        self.assertIn('<li id="changes-source-4" value="4"><a href="/patch/view/later-patch">', changes)
        self.assertNotIn('No changes to this zone', changes)

    def test_no_changes_is_one_calm_line(self):
        self.data['content_flags'] = []
        html = self.get()
        self.assertIn('href="#changes"', html)
        self.assertIn('No changes to this zone are recorded yet.', html)

    def test_guide_section_citations_as_numbered_notes(self):
        section = SimpleNamespace(
            pk=3, placement='dangers', heading='', anchor='guide-dangers', body='<p>Trains.</p>', columns=False,
            source='The old page', shows=True,
            citations=SimpleNamespace(all=lambda: [citation(fake_patch('a-patch', 'A patch')),
                                                   citation(text='A book')]))
        self.set_guide(sections=[section])
        html = self.get()
        dangers = html[html.index('id="guide-dangers"'):]
        self.assertIn('Source: The old page', dangers)  # its source line stays
        self.assertIn('<li id="guide-dangers-source-1"><a href="/patch/view/a-patch">May 2, 2001: A patch</a></li>',
                      dangers)
        self.assertIn('<li id="guide-dangers-source-2">A book</li>', dangers)

    def test_game_sections_render_from_the_cache(self):
        self.assertIn('Guard Bob', self.get())
        # Same cache key: the NPC table is the cached HTML, not rendered again
        self.data['npcs'][1]['name'] = 'Renamed_Guard'
        html = self.get()
        self.assertIn('Guard Bob', html)
        self.assertNotIn('Renamed Guard', html)
        # A new key (new game data) renders it again
        self.data['cache_key'] = 'zones:test:key2'
        self.assertIn('Renamed Guard', self.get())

    def test_tables_are_enhanced_not_replaced(self):
        html = self.get()
        self.assertIn('data-filter="NPCs"', html)
        self.assertIn('<th scope="col" data-sort-type="num">Level</th>', html)
        for column in ('>Race</th>', '>Gender</th>', '>HP</th>', 'Magic resist', 'Poison resist', '>Spawns</abbr>'):
            self.assertNotIn(column, html)  # detail left to each NPC's page and the downloads
        self.assertIn('js/zone-reference', html)
        self.assertIn('css/zone-reference', html)

    def test_numeric_zone_address_is_only_a_short_name(self):
        # the old <int:zone_id> route never matched (the view takes short_name); a number is just an unknown name
        from django.urls import resolve
        match = resolve('/zones/view/38')
        self.assertEqual(match.kwargs, {'short_name': '38'})

    # -- data files

    def read_csv(self, table):
        response = self.client.get(f'/zones/view/testzone/{table}.csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        text = response.content.decode()
        first, rest = text.split('\r\n', 1)
        return first, list(csv.DictReader(io.StringIO(rest)))

    def test_each_table_has_csv_and_json(self):
        html = self.get()
        import re
        csv_links = set(re.findall(r'href="/zones/view/testzone/([a-z-]+)\.csv" download>Download CSV</a>', html))
        json_links = set(re.findall(r'href="/zones/view/testzone/([a-z-]+)\.json" download>Download JSON</a>', html))
        self.assertTrue(csv_links)
        self.assertEqual(csv_links, json_links)  # every table offers both, the same way
        self.assertEqual(html.count('href="/zones/view/testzone.json" download>Download JSON</a>'), 1)
        _, rows = self.read_csv('npcs')
        payload = self.client.get('/zones/view/testzone/npcs.json').json()
        self.assertEqual(payload['source']['table'], 'NPCs')
        self.assertEqual([str(r['npc_id']) for r in payload['rows']], [r['npc_id'] for r in rows])
        self.assertEqual(self.client.get('/zones/view/testzone/nothing.json').status_code, 404)

    def test_csv_tables_keep_ids_and_raw_eras(self):
        comment, rows = self.read_csv('spawn-points')
        self.assertTrue(comment.startswith('# Test Zone (testzone), Spawn points'))
        self.assertIn('Page: https://archive.example.org/zones/view/testzone', comment)
        self.assertIn('TAKP release not recorded', comment)
        bat = next(r for r in rows if r['npc_id'] == '90104')
        self.assertEqual((bat['spawn2_id'], bat['spawnentry_min_expansion'], bat['spawnentry_max_expansion'],
                          bat['chance'], bat['eras']), ('4', '0', '2', '12', 'Kunark\u2013Velious'))
        helper = next(r for r in rows if r['npc_id'] == '90107')
        self.assertEqual(helper['helper'], 'yes')  # helpers stay in the data
        _, items = self.read_csv('items')
        chips = [r for r in items if r['item_id'] == '1']
        self.assertEqual(len(chips), 2)
        self.assertIn('Sept2000', {r['lootdrop_entries_content_flags_disabled'] for r in chips})
        for table in exports.TABLES:
            if table != 'quests':
                self.read_csv(table)

    def test_downloads_name_the_recorded_release(self):
        self.release = SimpleNamespace(label='TAKP release 2026-11-18, commit 15e39a3',
                                       release_date=datetime.date(2026, 11, 18), commit='15e39a3', sha256='ab' * 32,
                                       source_url='https://example.com/alkabor_latest.zip',
                                       loaded_at=datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc))
        comment, _ = self.read_csv('npcs')
        self.assertIn('Game data: TAKP release 2026-11-18, commit 15e39a3; tables created', comment)
        self.assertNotIn('not recorded', comment)
        source = self.client.get('/zones/view/testzone.json').json()['source']
        self.assertEqual(source['takp_release']['commit'], '15e39a3')
        self.assertEqual(source['takp_release']['release_date'], '2026-11-18')
        self.assertTrue(source['takp_release_note'].startswith('TAKP release 2026-11-18, commit 15e39a3'))

    def test_json_lists_the_changes(self):
        self.set_guide(changes=[change(1, 'Guards were added.', when_expansion=1,
                                       citations=[citation(fake_patch('a-patch', 'A patch'))])])
        changes = self.client.get('/zones/view/testzone.json').json()['changes']
        self.assertEqual(changes, [{'kind': 'editor', 'date': None, 'expansion': 'Kunark',
                                    'summary': 'Guards were added.', 'note': None,
                                    'citations': [{'n': 1, 'text': 'May 2, 2001: A patch', 'patch_slug': 'a-patch',
                                                   'url': 'https://archive.example.org/patch/view/a-patch'}]}])

    def test_unknown_table_is_not_found(self):
        self.assertEqual(self.client.get('/zones/view/testzone/secrets.csv').status_code, 404)

    def test_json_has_everything_and_its_source(self):
        response = self.client.get('/zones/view/testzone.json')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['source']['page'], 'https://archive.example.org/zones/view/testzone')
        self.assertIsNone(payload['source']['takp_release'])
        self.assertEqual(payload['changes'], [])
        self.assertEqual(payload['source']['csv']['npcs'], 'https://archive.example.org/zones/view/testzone/npcs.csv')
        self.assertEqual(set(payload['tables']), set(exports.TABLES))
        self.assertEqual(payload['zone']['zoneidnumber'], 901)
        self.assertEqual(payload['zem']['table'], '0.85')
        self.assertEqual(payload['content_flags'][0]['name'], 'OldPlane_Hate_Sky')


class ZemPageTests(SimpleTestCase):
    def test_zem_page_lists_every_zone_takp_first(self):
        zones = [{'short_name': 'befallen', 'long_name': 'Befallen', 'expansion': 0, 'zone_exp_multiplier': 1.6,
                  'zoneidnumber': 36}]
        recorded = [ZoneExperienceModifier(zone_short_name='befallen', server='P99', value=Decimal('0.80'),
                                           source='A test source')]
        zone_manager = mock.Mock()
        zone_manager.order_by.return_value.values.return_value = zones
        with mock.patch('zones.views.Zone', mock.Mock(objects=zone_manager)), \
                mock.patch('zones.views.ZoneExperienceModifier', mock.Mock(objects=mock.Mock(all=lambda: recorded))):
            response = self.client.get('/zones/zem')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn('<tr id="befallen">', html)
        self.assertIn('<strong>1.15</strong>*', html)
        self.assertIn('>P99</th>', html)
        self.assertIn('A test source', html)
        self.assertNotIn('never known to have changed', html)
        self.assertEqual(self.client.get('/zones/zem/').status_code, 301)


class ZoneNavigationTests(SimpleTestCase):
    """The zones sidebar's links, the maps page's own address, and the zone index's old tab addresses."""

    def test_maps_page_and_sidebar(self):
        response = self.client.get('/zones/maps')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('<h1 class="h3">Zone connection maps</h1>', html)
        for anchor in ('classic', 'kunark', 'velious'):
            self.assertIn(f'<div id="{anchor}">', html)
        sidebar = html[html.index('id="sideNav"'):html.index('</nav>', html.index('id="sideNav"'))]
        self.assertIn('href="/zones/maps" class="side-nav-item" aria-current="page">Maps</a>', sidebar)
        self.assertIn('href="/zones/zem" class="side-nav-item">ZEM</a>', sidebar)
        self.assertLess(sidebar.index('Zone Index'), sidebar.index('>Maps<'))
        self.assertNotIn('NPC Search', sidebar)
        self.assertNotIn('Factions', sidebar)
        self.assertEqual(self.client.get('/zones/maps/')['Location'], '/zones/maps')

    def test_zone_index_has_no_tabs_and_sends_old_tab_addresses_on(self):
        html = self.client.get('/zones/').content.decode()
        content = html[html.index('id="antonica-section"') - 2000:html.index('id="antonica-section"')]
        self.assertNotIn('role="tab"', content)
        self.assertNotIn('maps-tab-pane', html[:html.index('<script>', html.index('id="antonica-section"'))])
        script = html[html.rindex("const hash = window.location.hash"):]
        for old in ("'#zem'", "'#maps'", "'#maps-tab-pane'", "'#kunark'"):
            self.assertIn(old, script)
        self.assertIn("window.location.replace('/zones/maps' + hash)", script)
        self.assertIn('href="/zones/maps">Maps of the World of Norrath', html)


class ChangeModelTests(SimpleTestCase):
    def test_a_change_needs_a_date_or_an_expansion_and_a_citation_a_source(self):
        from django.core.exceptions import ValidationError
        from zones.models import ZoneChange, ZoneCitation
        with self.assertRaises(ValidationError):
            ZoneChange(summary='Something').clean()
        ZoneChange(summary='Something', when_expansion=2).clean()
        ZoneChange(summary='Something', when_date=datetime.date(2001, 1, 1)).clean()
        with self.assertRaises(ValidationError):
            ZoneCitation(text='  ').clean()
        ZoneCitation(text='A book').clean()

    def test_release_label(self):
        from zones.models import GameDataRelease
        release = GameDataRelease(release_date=datetime.date(2026, 11, 18), commit='15e39a3',
                                  loaded_at=datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc))
        self.assertEqual(release.label, 'TAKP release 2026-11-18, commit 15e39a3')


class GuideImageAltTextTests(SimpleTestCase):
    """zones migration 0012: real alt text for the guides' images, changing nothing but the alt values."""
    migration = importlib.import_module('zones.migrations.0012_guide_image_alt_text')

    def test_every_listed_image_exists_and_gets_words_not_a_file_name(self):
        from django.contrib.staticfiles import finders
        rows = list(self.migration.rows())
        self.assertEqual(len(rows), 180)
        for row in rows:
            with self.subTest(src=row['src']):
                self.assertTrue(finders.find(row['src'].removeprefix('/static/')))
                self.assertEqual(row['old_alt'], row['src'].rsplit('/', 1)[-1])
                self.assertNotRegex(row['new_alt'], r'\.(jpe?g|png|gif)$')
        self.assertIn('Map of Befallen, 2 of 2', {row['new_alt'] for row in rows})

    def test_the_guard_sees_only_alt_values_as_the_same(self):
        before = '<p>Map</p><img src="/m.jpg" alt="m.jpg" style="border: 1px solid" />'
        self.assertEqual(self.migration.without_alts(before),
                         self.migration.without_alts(before.replace('alt="m.jpg"', 'alt="Map of Somewhere"')))
        self.assertNotEqual(self.migration.without_alts(before),
                            self.migration.without_alts(before.replace('<p>Map</p>', '<p>Maps</p>')))
