"""
A zone page's tables as data files, at permanent addresses:

    /zones/view/<short_name>/<table>.csv    one table (TABLES lists them)
    /zones/view/<short_name>.json           the whole reference: every table, the zone row and where it comes from

They come from the same cached data as the page (zones.reference) and keep what the page leaves out: IDs, the raw
min_expansion / max_expansion / content_flags columns of every table that has them, drop and spawn weights, helper
NPCs. One row per thing the server loads: a spawn point's NPC, an item's loot entry, a merchant's item. The `eras`
column is the page's era text, the zone's own expansion being the earliest era of everything in it.

A CSV's first line is a comment starting with "#" naming the page it comes from and the game data; spreadsheet and
data tools can skip it (pandas: comment='#').
"""
from collections import OrderedDict

from zones.reference import HELPER_RACES, era_text


def _era_columns(prefix, era):
    return {f'{prefix}min_expansion': era['min'], f'{prefix}max_expansion': era['max'],
            f'{prefix}content_flags': era['content_flags'],
            f'{prefix}content_flags_disabled': era['content_flags_disabled']}


def _eras(era):
    text = era['text'] if 'text' in era else era_text(era['eras'])
    flags = []
    for condition in era.get('conditions') or ():
        if condition['on']:
            flags.append('with content flag ' + ' or '.join(condition['on']))
        if condition['off']:
            flags.append('while content flag ' + ' or '.join(condition['off']) + ' is off')
    return '; '.join(p for p in [text or 'every era'] + flags if p)


def zone_lines(data):
    for e in data['exits']:
        yield dict({'zone_point_id': e['id'], 'number': e['number'], 'y': e['raw']['y'], 'x': e['raw']['x'],
                    'z': e['raw']['z'], 'target_zone_id': e['target_zone_id'], 'target_short_name': e['short_name'],
                    'target_long_name': e['long_name'], 'target_y': e['raw']['target_y'],
                    'target_x': e['raw']['target_x'], 'target_z': e['raw']['target_z']},
                   **_era_columns('', e['era']), eras=_eras(e['era']))


def npcs(data):
    for n in data['npcs']:
        yield {'npc_id': n['id'], 'name': n['name'], 'lastname': n['lastname'], 'level': n['level'],
               'maxlevel': n['max_level'] or n['level'], 'race': n['race'], 'class': n['class'],
               'gender': n['gender'], 'hp': n['hp'], 'MR': n['MR'], 'CR': n['CR'], 'FR': n['FR'], 'DR': n['DR'],
               'PR': n['PR'], 'loottable_id': n['loottable_id'], 'merchant_id': n['merchant_id'],
               'spawn_points': n['spawn_points'], 'spawn2_ids': ' '.join(str(i) for i in n['spawn2_ids']),
               'helper': HELPER_RACES.get(n['race'], ''), 'eras': _eras(n['era'])}


def spawn_points(data):
    for p in data['spawn_points']:
        point = dict({'spawn2_id': p['id'], 'spawngroup_id': p['spawngroup_id'], 'y': p['raw']['y'],
                      'x': p['raw']['x'], 'z': p['raw']['z'], 'respawntime': p['respawntime'],
                      'variance': p['variance'], 'enabled': p['enabled'], 'condition': p['condition']},
                     **_era_columns('spawn2_', p['era']))
        for e in p['entries']:
            yield dict(point, npc_id=e['id'], npc_name=e['name'], chance=e['chance'], mintime=e['mintime'],
                       maxtime=e['maxtime'], **_era_columns('spawnentry_', e['era']),
                       helper='yes' if e['helper'] else '', eras=_eras(e['era']))


def items(data):
    names = {n['id']: n for n in data['npcs']}
    for i in data['items']:
        for path in i['paths']:
            npc = names.get(path['npc_id'], {})
            yield dict({'item_id': i['id'], 'item_name': i['name'], 'slots': i['slots'], 'flags': i['flags'],
                        'npc_id': path['npc_id'], 'npc_name': npc.get('name', ''),
                        'loottable_id': path['loottable_id'], 'lootdrop_id': path['lootdrop_id'],
                        'multiplier': path['multiplier'], 'probability': path['probability'],
                        'droplimit': path['droplimit'], 'mindrop': path['mindrop'], 'chance': path['chance'],
                        'item_multiplier': path['item_multiplier'], 'minlevel': path['minlevel'],
                        'maxlevel': path['maxlevel']},
                       **_era_columns('lootdrop_', path['lootdrop_era']),
                       **_era_columns('lootdrop_entries_', path['entry_era']),
                       helper='yes' if npc.get('helper') else '', eras=_eras(path['era']))


def ground_spawns(data):
    for g in data['ground_spawns']:
        yield dict({'ground_spawn_id': g['id'], 'item_id': g['item_id'], 'item_name': g['name'],
                    'min_y': g['raw']['min_y'], 'max_y': g['raw']['max_y'], 'min_x': g['raw']['min_x'],
                    'max_x': g['raw']['max_x'], 'max_z': g['raw']['max_z'], 'max_allowed': g['max_allowed'],
                    'respawn_timer_ms': g['respawn_timer'], 'comment': g['comment']},
                   **_era_columns('', g['era']), eras=_eras(g['era']))


def fishing(data):
    for f in data['fishing']:
        yield dict({'fishing_id': f['row_id'], 'item_id': f['id'], 'item_name': f['name'],
                    'skill_level': f['skill_level'], 'chance_stored_unused': f['chance']},
                   **_era_columns('', f['era']), eras=_eras(f['era']))


def foraging(data):
    for f in data['forage']:
        yield dict({'forage_id': f['row_id'], 'item_id': f['id'], 'item_name': f['name'], 'level': f['level'],
                    'chance': f['chance']}, **_era_columns('', f['era']), eras=_eras(f['era']))


def merchants(data):
    for m in data['merchants']:
        spawn2_ids = ' '.join(str(loc['spawn2_id']) for loc in m['locations'])
        for stocked in m['inventory'] or [None]:
            row = {'npc_id': m['id'], 'npc_name': m['name'], 'merchant_id': m['merchant_id'],
                   'spawn2_ids': spawn2_ids}
            if stocked is None:
                yield dict(row, slot='', item_id='', item_name='', min_expansion='', max_expansion='',
                           content_flags='', content_flags_disabled='', eras='')
            else:
                yield dict(row, slot=stocked['slot'], item_id=stocked['id'], item_name=stocked['name'],
                           **_era_columns('', stocked['era']), eras=_eras(stocked['era']))


def map_labels(data):
    for label in data['map_labels']:
        yield {'label': label['label'], 'y': label['y'], 'x': label['x'], 'z': label['z']}


def quest_rows(quests, short_name, npc_ids):
    for q in quests:
        yield {'quest_id': q.id, 'name': q.name,
               'relation': 'starts here' if q.starting_zone == short_name else 'involves this zone',
               'starting_zone': q.starting_zone, 'starting_npc_id': q.starting_npc_id or '',
               'minimum_level': q.minimum_level, 'maximum_level': q.maximum_level,
               'expansion_introduced': q.expansion_introduced, 'repeatable': 'yes' if q.is_repeatable else 'no',
               'npcs_here': ' '.join(str(n.npc_id) for n in q.related_npcs.all() if n.npc_id in npc_ids),
               'reward_item_ids': ' '.join(str(r.item_id) for r in q.reward_items),
               'reward_items': '; '.join(f'{r.item_name} x{r.quantity}' if r.quantity > 1 else r.item_name
                                         for r in q.reward_items),
               'used_item_ids': ' '.join(str(i.item_id) for i in q.used_items),
               'used_items': '; '.join(i.name for i in q.used_items)}


# address name -> (what it is, rows from the zone's data)
TABLES = OrderedDict([
    ('zone-lines', ('Zone lines (zone_points)', zone_lines)),
    ('npcs', ('NPCs', npcs)),
    ('spawn-points', ('Spawn points, one row per NPC a spawn point can spawn', spawn_points)),
    ('items', ('Loot, one row per loot entry an item comes from', items)),
    ('ground-spawns', ('Ground spawns', ground_spawns)),
    ('fishing', ('Fishing', fishing)),
    ('foraging', ('Foraging', foraging)),
    ('merchants', ('Merchants, one row per item they sell', merchants)),
    ('map-labels', ('Labelled locations in the map files', map_labels)),
    ('quests', ('Quests the site documents', None)),
])
