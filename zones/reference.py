"""
The game data of a zone's reference page (/zones/view/<short_name>), read in a dozen bulk queries and cached.

What the page shows comes from TAKP's tables, read as the TAKP server reads them (~/workspace/eqmacemu/Server):

- zone: safe_x/y/z is the safe point, where Succor and Evacuate send a player (zone/spell_effects.cpp); canbind
  0 nobody can bind, 1 only the caster, 2 anyone (a city), 3 anyone inside the zone's bind areas
  (zone/zone.cpp Zone::IsBindArea); castoutdoor and canlevitate allow outdoor-only spells and levitation
  (zone/spells.cpp); cancombat 0 forbids combat; min_level, min_status and flag_needed keep players out
  (zone/zoning.cpp); graveyard_id and graveyard_time send corpses to a graveyard after that many minutes
  (zone/corpse.cpp); expansion is the expansion a player needs to zone in (zone/zoning.cpp). castdungeon is stored
  but never read: Zone::Init (zone/zone.cpp, "local attributes") copies the row's other flags, not this one.
- zone_points: a zone line's destination. x/y only pick the nearest line for a destination
  (Zone::GetClosestZonePoint) and are often placeholders; a target coordinate of 999999 keeps the player's own.
- spawn2 / spawngroup / spawnentry: respawntime and variance are seconds, the respawn falls within variance/2 either
  way (Spawn2::resetTimer); enabled 0 and a _condition hold a spawn back; spawnentry mintime/maxtime (both 1-24)
  limit an NPC to those game hours. A spawn point picks one of the NPCs its era and content flags allow, in
  proportion to their chance (SpawnGroup::GetNPCType, zone/spawngroup.cpp): the chances are weights, not
  percentages.
- loot: lootdrop and lootdrop_entries rows are loaded only when their era and content flags allow
  (Zone::LoadLootTables, zone/zone_loot.cpp); an entry is loaded only under a lootdrop that is.
- ground_spawns: only the zone's own rows, up to max_allowed at once, anywhere in the min/max x/y box
  (ZoneDatabase::LoadGroundSpawns, zone/object.cpp); respawn_timer is milliseconds.
- fishing: the server ignores the chance column and weighs every catch the same, and adds four catches every zone has
  (ZoneDatabase::GetZoneFishing, zone/forage.cpp). forage: chance is a weight among the items the forager's skill
  reaches (GetZoneForage).
- Race 127 (InvisibleMan) and 240 (TeleportMan), common/races.h, are invisible helper NPCs that scripts use.

Eras. Rows of spawn2, spawnentry, lootdrop, lootdrop_entries, merchantlist, ground_spawns, fishing, forage and
zone_points are loaded only when ContentFilterCriteria::apply passes them
(common/repositories/criteria/content_filter_criteria.h): min_expansion <= the server's expansion (or -1),
max_expansion >= it (or -1), every expansion on comparing as 99; content_flags empty or naming a flag that is on;
content_flags_disabled empty or naming a flag that is off. A player can't zone in before the zone's own expansion, so
that is the earliest era of everything in it. Each row here carries the eras it loads in (`era`), as a set of
the expansion values a TAKP server can run: 0-4, and 99 for every expansion on.

Caching. Building a big dungeon's data takes a second or more, so it is cached (the site's Redis cache) under a key
made of SCHEMA, the zone, a stamp of the game tables it reads and a stamp of the zone's map files. The table stamp is
each table's CREATE_TIME and UPDATE_TIME in information_schema, so loading a TAKP release (the tables are dropped and
created again) or editing a row gives new keys at once; it is itself cached STAMP_SECONDS. The data also expires after
CACHE_SECONDS, in case a change leaves no trace in information_schema (MariaDB forgets UPDATE_TIME on restart, which
only costs one rebuild). `manage.py refresh_zone_pages` starts a new generation (and can build every zone ahead), and
`manage.py load_takp_release` clears the whole cache. The site's own records on the page (zone guide text, quests,
patch history, recorded ZEMs) are read on every request, so edits to them show at once.
"""
import datetime
import hashlib
import os
import re
from collections import Counter, OrderedDict

from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.db import connections
from django.template.loader import get_template

from common.expansion import ERA_SHORT_NAMES, EXPANSION_FILTER_MAX

SCHEMA = 4  # change when the shape of the cached data changes
CACHE_SECONDS = 60 * 60 * 24
STAMP_SECONDS = 60
GAME_DB = 'game_database'
GAME_TABLES = ('zone', 'zone_points', 'graveyard', 'spawn2', 'spawngroup', 'spawnentry', 'npc_types',
               'loottable_entries', 'lootdrop', 'lootdrop_entries', 'items', 'ground_spawns', 'fishing', 'forage',
               'merchantlist', 'content_flags')
GENERATION_KEY = 'zones:reference:generation'
STAMP_KEY = 'zones:reference:stamp'

HELPER_RACES = {127: 'InvisibleMan', 240: 'TeleportMan'}  # common/races.h: invisible NPCs that scripts use
PRESERVE_COORDINATE = 999999  # zone_points target: keep the player's own coordinate (zone/zoning.cpp)
MAP_FILE_SUFFIXES = ('', '_1', '_2', '_3')
# Catches every zone's water gives, whatever the fishing table says (ZoneDatabase::GetZoneFishing)
FISHING_EVERYWHERE = ((13019, 'Fresh Fish'), (13076, 'Fish Scales'), (7007, 'Rusty Dagger'),
                      (1038, 'Tattered Cloth Sandal'))
# Zones whose ways out are not zone lines, so zone_points lists none (kept from the earlier zone page)
SCRIPTED_EXITS = {
    'oot': (('freporte', 'East Freeport'), ('butcher', 'Butcherblock Mountains')),  # the boats, quest scripts
    'growthplane': (('wakening', 'The Wakening Land'),),  # the way in from the Wakening Land is one-way
}
BIND_RULES = {
    0: 'Nobody can bind here',
    1: 'Only casters can bind, and only themselves',
    2: 'Anyone can be bound here',
    3: 'Casters can bind themselves; others only in certain areas',
}
REGION_TEMPLATES = ('antonica', 'odus_faydwer', 'kunark', 'velious', 'planes', 'luclin', 'planesofpower')
ALL_ON = EXPANSION_FILTER_MAX  # what a server with every expansion on compares min/max_expansion with
ERA_VALUES = (0, 1, 2, 3, 4, ALL_ON)


# -- formatting ------------------------------------------------------------------------------------------------

def era_name(value):
    return ERA_SHORT_NAMES.get(value, f'expansion {value}')


def era_set(min_expansion, max_expansion):
    """The expansion values a TAKP server loads a row in, by ContentFilterCriteria's test on min/max_expansion."""
    low = -1 if min_expansion is None else int(min_expansion)
    high = -1 if max_expansion is None else int(max_expansion)
    return frozenset(e for e in ERA_VALUES if (low <= e or low == -1) and (high >= e or high == -1))


def zone_era_set(expansion):
    """The eras a zone can be entered in: from its expansion on (zone/zoning.cpp); every era when it has none."""
    if expansion is None or int(expansion) <= 0:
        return frozenset(ERA_VALUES)
    return frozenset(e for e in ERA_VALUES if e >= int(expansion))


def _era_shape(eras):
    """(shape, low, high) of a set of eras: 'every', 'from', 'through', 'between', 'only', or 'other'/'never'/'all-on'."""
    if not eras:
        return 'never', None, None
    named = sorted(e for e in eras if e in ERA_SHORT_NAMES)
    every = ALL_ON in eras
    if not named:
        return 'all-on', None, None
    if named != list(range(named[0], named[-1] + 1)):
        return 'other', None, None
    low, high = named[0], named[-1]
    if high == max(ERA_SHORT_NAMES) and every:
        return ('every' if low == 0 else 'from'), low, high
    if low == high:
        return 'only', low, high
    return ('through' if low == 0 else 'between'), low, high


def era_text(eras):
    """
    A set of eras as a short label. TAKP's min_expansion and max_expansion both include the expansion they name
    (common/repositories/criteria/content_filter_criteria.h): '' for every era, 'Luclin+' (from Luclin on), 'through
    Velious', 'Kunark–Velious', 'Kunark only', 'only with every expansion on', or 'never'.
    """
    shape, low, high = _era_shape(eras)
    if shape == 'never':
        return 'never'
    if shape == 'all-on':
        return 'only with every expansion on'
    if shape == 'other':
        named = sorted(e for e in eras if e in ERA_SHORT_NAMES)
        return ', '.join(era_name(e) for e in named) + (' and with every expansion on' if ALL_ON in eras else '')
    return {'every': '', 'from': f'{era_name(low)}+', 'only': f'{era_name(low)} only',
            'through': f'through {era_name(high)}',
            'between': f'{era_name(low)}\u2013{era_name(high)}'}[shape]


def _after(high):
    """The era after high, as the end of 'not from ... on'."""
    return f'from {era_name(high + 1)} on' if high + 1 in ERA_SHORT_NAMES else 'with every expansion on'


def era_sentence(era, verb='Loads'):
    """
    A row's eras as a full sentence, for the short label's hover: 'Spawns from Luclin on', 'Drops through Velious,
    not from Luclin on', 'Sold from Kunark through Velious, not from Luclin on', 'Appears in Kunark only'.
    """
    eras = era.get('eras', frozenset())
    text = era.get('text', '')
    if text.startswith('never ('):
        return f'Never: {text[7:-1]}'
    shape, low, high = _era_shape(eras)
    if shape == 'every':
        return f'{verb} in every era'
    if shape == 'from':
        return f'{verb} from {era_name(low)} on'
    if shape == 'through':
        return f'{verb} through {era_name(high)}, not {_after(high)}'
    if shape == 'between':
        return f'{verb} from {era_name(low)} through {era_name(high)}, not {_after(high)}'
    if shape == 'only':
        return f'{verb} in {era_name(low)} only'
    if shape == 'never':
        return f'Never: its limits leave out every era'
    return f'{verb}: {era_text(eras)}'


def expansion_range(min_expansion, max_expansion):
    """The eras a row's min/max_expansion allow, as text ('' when it isn't limited); see era_text."""
    return era_text(era_set(min_expansion, max_expansion))


def flag_names(text):
    """The content flags a content_flags or content_flags_disabled column names (comma-separated)."""
    return [name.strip() for name in (text or '').split(',') if name.strip()]


def row_era(min_expansion, max_expansion, content_flags, content_flags_disabled, zone_eras, within=None):
    """
    The eras and content flags a row loads with, inside the zone's eras (and `within`, the eras of what the row
    belongs to, e.g. a spawn entry's spawn point). 'own' is True when the row's own limits narrow what it belongs to,
    so the row is worth labelling, and 'narrows' when its eras (not only its content flags) do; 'conditions' lists its flag condition ({'on': [...], 'off': [...]}, any one flag
    of a list being enough), empty when it has none.
    """
    raw = era_set(min_expansion, max_expansion)
    outer = zone_eras if within is None else within
    eras = raw & outer
    on, off = flag_names(content_flags), flag_names(content_flags_disabled)
    text = era_text(eras)
    if not eras and raw:
        text = f'never ({era_text(raw)}, outside the eras it belongs to)'
    elif not raw:
        text = 'never (its limits leave out every era)'
    return {'min': -1 if min_expansion is None else int(min_expansion),
            'max': -1 if max_expansion is None else int(max_expansion),
            'content_flags': ','.join(on), 'content_flags_disabled': ','.join(off),
            'eras': eras, 'text': text, 'own': eras != outer or bool(on or off), 'narrows': eras != outer,
            'conditions': [{'on': on, 'off': off}] if on or off else []}


def union_era(eras, zone_eras):
    """One era for several rows (an NPC at its spawn points): the eras any of them loads in; a flag condition only
    when every row has one."""
    sets = [e['eras'] for e in eras]
    combined = frozenset().union(*sets) if sets else frozenset()
    conditions = []
    if eras and all(e['conditions'] for e in eras):
        for e in eras:
            for condition in e['conditions']:
                if condition not in conditions:
                    conditions.append(condition)
    text = era_text(combined)
    return {'eras': combined, 'text': text, 'own': combined != zone_eras or bool(conditions),
            'narrows': combined != zone_eras,
            'conditions': conditions}


def duration(seconds):
    """'45 s', '6 min 40 s', '1 h 12 min', '3 d 2 h'; '' for none."""
    seconds = int(round(seconds or 0))
    if seconds <= 0:
        return ''
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    parts = [(days, 'd'), (hours, 'h'), (minutes, 'min'), (secs, 's')]
    shown = [f'{n} {unit}' for n, unit in parts if n]
    return ' '.join(shown[:2])


def respawn_text(respawn, variance):
    """A spawn point's respawn: '6 min 40 s', '22 min ± 2 min' (the server picks within variance/2 either way)."""
    text = duration(respawn)
    if text and variance:
        spread = duration(int(variance) / 2)
        if spread:
            text += f' ± {spread}'
    return text


def coordinate(value):
    """A coordinate as the game's /loc would read it: whole numbers, no '-0'."""
    number = int(round(float(value)))
    return number if number else 0


def map_label(text):
    """A map file label as words: underscores are spaces, a backtick is an apostrophe."""
    return re.sub(r'\s+', ' ', text.replace('_', ' ').replace('`', "'")).strip()


def item_flags(magic, lore, nodrop):
    """The item's flags as its page shows them (items/templates/items/item_stats_template.html)."""
    flags = []
    if magic:
        flags.append('MAGIC')
    if lore and lore.startswith('*'):
        flags.append('LORE')
    if nodrop == 0:
        flags.append('NODROP')
    return ' '.join(flags)


def combined_expansion(ranges):
    """The widest (min, max) over a list of (min_expansion, max_expansion) pairs, -1 meaning no limit."""
    mins = [int(low) for low, _ in ranges]
    maxes = [int(high) for _, high in ranges]
    low = -1 if not mins or any(m <= 0 for m in mins) else min(mins)
    high = -1 if not maxes or any(m in (-1, EXPANSION_FILTER_MAX) for m in maxes) else max(maxes)
    return low, high


def parse_loc(text):
    """A /loc from an address's ?loc=y,x[,z]: (y, x, z or None), or None when it isn't one."""
    parts = (text or '').replace(' ', '').split(',')
    if len(parts) not in (2, 3):
        return None
    try:
        values = [float(p) for p in parts]
    except ValueError:
        return None
    if any(abs(v) > 100000 or v != v for v in values):
        return None
    y, x = coordinate(values[0]), coordinate(values[1])
    return (y, x, coordinate(values[2]) if len(values) == 3 else None)


# -- map files --------------------------------------------------------------------------------------------------

def map_file_paths(short_name):
    """The zone's map files (static/assets/maps/<short_name>[_1-3].txt) that exist, as file system paths."""
    paths = []
    for suffix in MAP_FILE_SUFFIXES:
        found = finders.find(f'assets/maps/{short_name}{suffix}.txt')
        if found:
            paths.append(found)
    return paths


def map_files_stamp(short_name):
    """Changes when a map file is added, removed or edited."""
    parts = []
    for path in map_file_paths(short_name):
        stat = os.stat(path)
        parts.append(f'{os.path.basename(path)}:{stat.st_size}:{int(stat.st_mtime)}')
    return hashlib.md5('|'.join(parts).encode()).hexdigest()[:10]


def parse_map_labels(lines, base_lines=None):
    """
    The labels (P lines) of map files: [{'label', 'y', 'x', 'z'}], in /loc coordinates. A label line is
    "P x, y, z, r, g, b, size, text"; map files store x and y negated, so /loc is (-y, -x, z), as the interactive map
    draws them (static/leafmap.js). Repeats of a label at the same place, and labels off the map, are dropped.

    Map makers park a legend (credits, a list of named NPCs, drawn boxes) off to one side of the map, so only labels
    within the area the base file's lines cover (base_lines, default lines), and a margin, mark a place.
    """
    lines = [line.strip() for line in lines]
    xs, ys = [], []
    for line in (lines if base_lines is None else [b.strip() for b in base_lines]):
        if line.startswith('L '):
            try:
                values = [float(p) for p in line[2:].split(',')[:6]]
            except ValueError:
                continue
            if len(values) == 6:
                xs += [values[0], values[3]]
                ys += [values[1], values[4]]
    bounds = None
    if xs:
        margin_x, margin_y = (max(xs) - min(xs)) * 0.05 + 10, (max(ys) - min(ys)) * 0.05 + 10
        bounds = (min(xs) - margin_x, max(xs) + margin_x, min(ys) - margin_y, max(ys) + margin_y)
    labels = OrderedDict()
    for line in lines:
        if not line.startswith('P '):
            continue
        parts = line[2:].split(',', 7)
        if len(parts) < 8:
            continue
        try:
            x, y, z = (float(p) for p in parts[:3])
        except ValueError:
            continue
        if bounds and not (bounds[0] <= x <= bounds[1] and bounds[2] <= y <= bounds[3]):
            continue
        text = map_label(parts[7])
        if not text:
            continue
        entry = {'label': text, 'y': coordinate(-y), 'x': coordinate(-x), 'z': coordinate(z)}
        labels.setdefault((text.lower(), entry['y'], entry['x']), entry)
    return sorted(labels.values(), key=lambda e: (e['label'].lower(), e['y'], e['x']))


def read_map_labels(short_name):
    lines, base_lines = [], None
    for path in map_file_paths(short_name):
        with open(path, encoding='utf-8', errors='replace') as handle:
            content = handle.readlines()
        if os.path.basename(path) == f'{short_name}.txt':
            base_lines = content  # the base file: the zone's geometry; _1 to _3 are labels and extras
        lines.extend(content)
    if base_lines is not None and not any(line.startswith('L ') for line in base_lines):
        base_lines = None
    return parse_map_labels(lines, base_lines)


def outline_path(lines):
    """
    The L lines of a map file as one SVG path in the file's own x and y (the map's screen coordinates: a /loc
    (y, x) is at (-x, -y)), rounded to whole units, a line that starts where the last ended continuing it; and the
    box (min x, min y, width, height) it covers. None without lines.
    """
    parts, last = [], None
    xs, ys = [], []
    for line in lines:
        line = line.strip()
        if not line.startswith('L '):
            continue
        try:
            x1, y1, _, x2, y2, _ = (round(float(p)) for p in line[2:].split(',')[:6])
        except ValueError:
            continue
        if (x1, y1) != last:
            parts.append(f'M{x1} {y1}')
        parts.append(f'L{x2} {y2}')
        last = (x2, y2)
        xs += [x1, x2]
        ys += [y1, y2]
    if not parts:
        return None
    return {'d': ''.join(parts), 'box': (min(xs), min(ys), max(xs) - min(xs) or 1, max(ys) - min(ys) or 1)}


def map_outline(short_name):
    """
    The zone's outline for a small map of one /loc (the ?loc= address without JavaScript): the base map file's
    lines (the other files' when it has none), cached with the map files' stamp.
    """
    key = f'zones:outline:{short_name.lower()}:{map_files_stamp(short_name)}'
    outline = cache.get(key)
    if outline is None:
        base, others = [], []
        for path in map_file_paths(short_name):
            with open(path, encoding='utf-8', errors='replace') as handle:
                (base if os.path.basename(path) == f'{short_name}.txt' else others).extend(handle.readlines())
        outline = outline_path(base) or outline_path(others) or {}
        cache.set(key, outline, CACHE_SECONDS)
    return outline or None


def loc_figure(outline, loc):
    """
    What the small map of a /loc draws: the outline's view box widened to hold the point, with a margin, and the
    point (-x, -y) in its coordinates, and the X's half size and stroke in those units.
    """
    px, py = -loc[1], -loc[0]
    min_x, min_y, width, height = outline['box']
    low_x, low_y = min(min_x, px), min(min_y, py)
    high_x, high_y = max(min_x + width, px), max(min_y + height, py)
    size = max(high_x - low_x, high_y - low_y, 1)
    margin = size * 0.04
    return {'view_box': f'{low_x - margin:g} {low_y - margin:g} {high_x - low_x + 2 * margin:g} '
                        f'{high_y - low_y + 2 * margin:g}',
            'x': px, 'y': py, 'arm': round(size * 0.025, 1)}


# -- regions (the zone index's own lists) ----------------------------------------------------------------------

_regions = {}


def zone_regions():
    """
    {short_name: (region, group)} from the zone index's region lists (zones/templates/zones/<region>.html): the
    region is the list's heading (Antonica, Kunark...), the group the bold heading above the link (Cities, Dungeons...)
    where the list has one.
    """
    if _regions:
        return _regions
    token = re.compile(r'eq-header[^>]*>\s*([^<]+?)\s*<|font-weight: bold;">\s*([^<]+?)\s*<|/zones/view/(\w+)')
    for name in REGION_TEMPLATES:
        source = get_template(f'zones/{name}.html').template.source
        region = group = None
        for header, bold, short_name in token.findall(source):
            if header:
                region, group = header, None
            elif bold:
                group = bold
            elif short_name and region:
                _regions.setdefault(short_name, (region, group))
    return _regions


# -- building --------------------------------------------------------------------------------------------------

def _rows(cursor, sql, params=()):
    cursor.execute(sql, params)
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _placeholders(values):
    return ', '.join(['%s'] * len(values))


def build_zone_reference(short_name):
    """The zone's game data as plain values (cacheable), or None when the zone table has no such zone."""
    with connections[GAME_DB].cursor() as cursor:
        zones = _rows(cursor, """SELECT short_name, long_name, zoneidnumber, expansion, safe_x, safe_y, safe_z,
                                        zone_exp_multiplier, hotzone, canbind, cancombat, canlevitate, castoutdoor,
                                        castdungeon, min_level, min_status, flag_needed, graveyard_id, graveyard_time
                                 FROM zone WHERE short_name = %s""", [short_name])
        if not zones:
            return None
        zone = zones[0]
        zone_id = zone['zoneidnumber']
        zone_eras = zone_era_set(zone['expansion'])
        data = {'zone': zone, 'short_name': zone['short_name'], 'zone_eras': zone_eras,
                'zone_era_text': era_text(zone_eras),
                'built': datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)}
        created = _rows(cursor, """SELECT CREATE_TIME AS created FROM information_schema.TABLES
                                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'zone'""")
        data['tables_created'] = created[0]['created'] if created else None

        # Names the zone table gives more than one zone (Plane of Earth, Plane of Time)
        shared = _rows(cursor, "SELECT long_name FROM zone GROUP BY long_name HAVING COUNT(*) > 1")
        shared_names = {row['long_name'] for row in shared}
        data['same_name_zones'] = _rows(cursor, """SELECT short_name, zoneidnumber FROM zone
                                                   WHERE long_name = %s AND short_name <> %s
                                                   ORDER BY zoneidnumber""", [zone['long_name'], short_name])

        data.update(_connections(cursor, zone, shared_names, zone_eras))
        data['graveyard'] = _graveyard(cursor, zone)

        spawn_rows = _rows(cursor, """SELECT s.id AS spawn2_id, s.spawngroupID, s.x, s.y, s.z, s.respawntime,
                                             s.variance, s.enabled, s._condition AS spawn_condition,
                                             s.min_expansion, s.max_expansion, s.content_flags,
                                             s.content_flags_disabled,
                                             se.chance, se.mintime, se.maxtime, se.min_expansion AS se_min,
                                             se.max_expansion AS se_max, se.content_flags AS se_flags,
                                             se.content_flags_disabled AS se_flags_off,
                                             n.id AS npc_id, n.name, n.lastname, n.race, n.class AS npc_class, n.gender,
                                             n.level, n.maxlevel, n.hp, n.MR, n.CR, n.FR, n.DR, n.PR, n.merchant_id,
                                             n.loottable_id
                                      FROM spawn2 s
                                        JOIN spawnentry se ON se.spawngroupID = s.spawngroupID
                                        JOIN npc_types n ON n.id = se.npcID
                                      WHERE s.zone = %s
                                      ORDER BY s.id, se.chance DESC, n.name""", [short_name])
        data['spawn_points'] = _spawn_points(spawn_rows, zone_eras)
        data['npcs'] = _npcs(data['spawn_points'], spawn_rows, zone_eras)
        monsters = [n for n in data['npcs'] if not n['helper']]
        levels = [n['level'] for n in monsters if n['level']] + [n['max_level'] for n in monsters if n['max_level']]
        data['npc_levels'] = (min(levels), max(levels)) if levels else None
        data['helper_npcs'] = sum(1 for n in data['npcs'] if n['helper'])
        data['typical_respawn'] = _typical_respawn(data['spawn_points'])

        data['items'] = _items(cursor, data['npcs'], zone_eras)
        data['ground_spawns'] = _ground_spawns(cursor, zone_id, zone_eras)
        data['fishing'] = _rows(cursor, """SELECT f.id AS row_id, i.id, i.Name AS name, i.icon, f.skill_level,
                                                  f.chance, f.min_expansion, f.max_expansion, f.content_flags,
                                                  f.content_flags_disabled
                                           FROM fishing f JOIN items i ON i.id = f.Itemid
                                           WHERE f.zoneid = %s ORDER BY f.skill_level, i.Name""", [zone_id])
        data['forage'] = _rows(cursor, """SELECT f.id AS row_id, i.id, i.Name AS name, i.icon, f.level, f.chance,
                                                 f.min_expansion, f.max_expansion, f.content_flags,
                                                 f.content_flags_disabled
                                          FROM forage f JOIN items i ON i.id = f.Itemid
                                          WHERE f.zoneid = %s ORDER BY f.level, i.Name""", [zone_id])
        for row in data['fishing'] + data['forage']:
            row['era'] = row_era(row.pop('min_expansion'), row.pop('max_expansion'), row.pop('content_flags'),
                                 row.pop('content_flags_disabled'), zone_eras)
        data['fishing_everywhere'] = [{'id': i, 'name': n} for i, n in FISHING_EVERYWHERE]
        data['merchants'] = _merchants(cursor, data['spawn_points'], spawn_rows, zone_eras)
        data['content_flags'] = _content_flags(cursor, data)
        _note_flags(data)

    data['map_labels'] = read_map_labels(short_name)
    data['region'] = zone_regions().get(short_name)
    return data


def _connections(cursor, zone, shared_names, zone_eras):
    """Zone lines out of the zone (exits), the zones they lead to, and zones with a line into it."""
    rows = _rows(cursor, """SELECT zp.id, zp.number, zp.x, zp.y, zp.z, zp.target_x, zp.target_y, zp.target_z,
                                   zp.target_zone_id, zp.min_expansion, zp.max_expansion, zp.content_flags,
                                   zp.content_flags_disabled, z.short_name, z.long_name
                            FROM zone_points zp LEFT JOIN zone z ON z.zoneidnumber = zp.target_zone_id
                            WHERE zp.zone = %s
                            ORDER BY z.long_name, zp.number""", [zone['short_name']])
    exits = []
    adjacent = OrderedDict()
    for row in rows:
        near = None
        if (row['x'] or row['y']) and abs(row['x']) < PRESERVE_COORDINATE and abs(row['y']) < PRESERVE_COORDINATE:
            near = (coordinate(row['y']), coordinate(row['x']))
        arrive = tuple(None if abs(row[k]) >= PRESERVE_COORDINATE else coordinate(row[k])
                       for k in ('target_y', 'target_x', 'target_z'))
        name = row['long_name'] or f"Zone {row['target_zone_id']}"
        exits.append({'id': row['id'], 'number': row['number'], 'short_name': row['short_name'], 'long_name': name,
                      'target_zone_id': row['target_zone_id'], 'shared_name': name in shared_names,
                      'near': near, 'arrive': arrive,
                      'raw': {k: row[k] for k in ('x', 'y', 'z', 'target_x', 'target_y', 'target_z')},
                      'era': row_era(row['min_expansion'], row['max_expansion'], row['content_flags'],
                                     row['content_flags_disabled'], zone_eras)})
        if row['short_name'] and row['short_name'] != zone['short_name']:
            adjacent.setdefault(row['short_name'], {'short_name': row['short_name'], 'long_name': name,
                                                    'shared_name': name in shared_names, 'scripted': False})
    if not adjacent:
        for short_name, long_name in SCRIPTED_EXITS.get(zone['short_name'], ()):
            adjacent[short_name] = {'short_name': short_name, 'long_name': long_name, 'shared_name': False,
                                    'scripted': True}
    incoming = _rows(cursor, """SELECT DISTINCT z.short_name, z.long_name
                                FROM zone_points zp JOIN zone z ON z.short_name = zp.zone
                                WHERE zp.target_zone_id = %s AND zp.zone <> %s
                                ORDER BY z.long_name""", [zone['zoneidnumber'], zone['short_name']])
    entered_from = [dict(row, shared_name=row['long_name'] in shared_names) for row in incoming
                    if row['short_name'] not in adjacent]
    return {'exits': exits, 'adjacent': list(adjacent.values()), 'entered_from': entered_from}


def _graveyard(cursor, zone):
    if not zone['graveyard_id'] or zone['graveyard_id'] <= 0:
        return None
    rows = _rows(cursor, """SELECT g.x, g.y, g.z, z.short_name, z.long_name
                            FROM graveyard g LEFT JOIN zone z ON z.zoneidnumber = g.zone_id
                            WHERE g.id = %s""", [int(zone['graveyard_id'])])
    if not rows:
        return None
    row = rows[0]
    return {'short_name': row['short_name'], 'long_name': row['long_name'], 'minutes': zone['graveyard_time'],
            'loc': (coordinate(row['y']), coordinate(row['x']), coordinate(row['z']))}


def _spawn_points(spawn_rows, zone_eras):
    """Every spawn point (spawn2 row) in the table's order, each with the NPCs its spawn group can put there."""
    points = OrderedDict()
    for row in spawn_rows:
        point = points.get(row['spawn2_id'])
        if point is None:
            notes = []
            if not row['enabled']:
                notes.append('starts disabled')
            if row['spawn_condition']:
                notes.append('needs a spawn condition')
            point = points[row['spawn2_id']] = {
                'id': row['spawn2_id'], 'spawngroup_id': row['spawngroupID'],
                'loc': (coordinate(row['y']), coordinate(row['x']), coordinate(row['z'])),
                'raw': {'x': row['x'], 'y': row['y'], 'z': row['z']},
                'respawntime': row['respawntime'], 'variance': row['variance'],
                'respawn': respawn_text(row['respawntime'], row['variance']),
                'enabled': row['enabled'], 'condition': row['spawn_condition'],
                'notes': ', '.join(notes),
                'era': row_era(row['min_expansion'], row['max_expansion'], row['content_flags'],
                               row['content_flags_disabled'], zone_eras),
                'entries': [], 'npc_ids': []}
        if row['npc_id'] in point['npc_ids']:
            continue  # spawnentry lists the NPC twice; the server's DISTINCT query loads it once
        point['npc_ids'].append(row['npc_id'])
        hours = ''
        if row['mintime'] and row['maxtime'] and row['mintime'] <= 24 and row['maxtime'] <= 24:
            hours = f"{row['mintime']:02d}:00–{row['maxtime']:02d}:00"
        point['entries'].append({
            'id': row['npc_id'], 'name': row['name'], 'chance': row['chance'], 'hours': hours,
            'mintime': row['mintime'], 'maxtime': row['maxtime'], 'helper': row['race'] in HELPER_RACES,
            'era': row_era(row['se_min'], row['se_max'], row['se_flags'], row['se_flags_off'], zone_eras,
                           within=point['era']['eras'])})
    result = list(points.values())
    for point in result:
        point['helper_only'] = all(e['helper'] for e in point['entries'])
    return result


def _npcs(spawn_points, spawn_rows, zone_eras):
    """Every NPC that spawns in the zone, once, with its spawn points and the eras it can spawn in."""
    npcs = OrderedDict()
    for row in spawn_rows:
        if row['npc_id'] not in npcs:
            npcs[row['npc_id']] = {
                'id': row['npc_id'], 'name': row['name'], 'lastname': row['lastname'] or '', 'race': row['race'],
                'class': row['npc_class'], 'gender': row['gender'], 'level': row['level'],
                'max_level': row['maxlevel'] if row['maxlevel'] and row['maxlevel'] > row['level'] else 0,
                'hp': row['hp'], 'MR': row['MR'], 'CR': row['CR'], 'FR': row['FR'], 'DR': row['DR'], 'PR': row['PR'],
                'loottable_id': row['loottable_id'], 'merchant_id': row['merchant_id'],
                'helper': row['race'] in HELPER_RACES, 'spawn2_ids': [], 'eras': []}
    for point in spawn_points:
        for entry in point['entries']:
            npc = npcs[entry['id']]
            npc['spawn2_ids'].append(point['id'])
            # where the NPC can appear: the spawn point's eras and flags, and its entry's
            npc['eras'].append({'eras': entry['era']['eras'],
                                'conditions': point['era']['conditions'] + entry['era']['conditions']})
    result = []
    for npc in npcs.values():
        npc['spawn_points'] = len(npc['spawn2_ids'])
        npc['era'] = union_era(npc.pop('eras'), zone_eras)
        result.append(npc)
    return sorted(result, key=lambda n: (n['name'].lower().lstrip('#_'), n['id']))


def _typical_respawn(spawn_points):
    """The respawn time most of the zone's spawn points have (helpers' left out): (seconds, points, of)."""
    times = Counter(p['respawntime'] for p in spawn_points if not p['helper_only'] and p['respawntime'])
    if not times:
        return None
    seconds, count = times.most_common(1)[0]
    return {'seconds': seconds, 'text': duration(seconds), 'points': count, 'of': sum(times.values())}


def _items(cursor, npcs, zone_eras):
    """Items the zone's NPCs can drop, each with the NPCs that drop it and the loot entries it comes from."""
    npc_ids = [n['id'] for n in npcs if n['loottable_id'] and n['loottable_id'] > 0]
    if not npc_ids:
        return []
    by_npc = {n['id']: n for n in npcs}
    rows = _rows(cursor, f"""SELECT n.id AS npc_id, lte.loottable_id, lte.lootdrop_id, lte.multiplier,
                                    lte.probability, lte.droplimit, lte.mindrop,
                                    ld.min_expansion AS ld_min, ld.max_expansion AS ld_max,
                                    ld.content_flags AS ld_flags, ld.content_flags_disabled AS ld_flags_off,
                                    lde.chance, lde.multiplier AS item_multiplier, lde.minlevel, lde.maxlevel,
                                    lde.min_expansion, lde.max_expansion, lde.content_flags,
                                    lde.content_flags_disabled,
                                    i.id, i.Name AS name, i.icon, i.slots, i.magic, i.lore, i.nodrop
                             FROM npc_types n
                               JOIN loottable_entries lte ON lte.loottable_id = n.loottable_id
                               JOIN lootdrop ld ON ld.id = lte.lootdrop_id
                               JOIN lootdrop_entries lde ON lde.lootdrop_id = lte.lootdrop_id
                               JOIN items i ON i.id = lde.item_id
                             WHERE n.id IN ({_placeholders(npc_ids)})""", npc_ids)
    items = OrderedDict()
    for row in sorted(rows, key=lambda r: (r['name'].lower(), r['id'], by_npc[r['npc_id']]['name'].lower(),
                                           r['npc_id'], r['loottable_id'], r['lootdrop_id'])):
        item = items.get(row['id'])
        if item is None:
            item = items[row['id']] = {'id': row['id'], 'name': row['name'], 'icon': row['icon'],
                                       'slots': row['slots'],
                                       'flags': item_flags(row['magic'], row['lore'], row['nodrop']),
                                       'npcs': [], 'paths': []}
        # A drop loads only if its lootdrop and its entry both pass (zone/zone_loot.cpp)
        drop = row_era(row['ld_min'], row['ld_max'], row['ld_flags'], row['ld_flags_off'], zone_eras)
        entry = row_era(row['min_expansion'], row['max_expansion'], row['content_flags'],
                        row['content_flags_disabled'], zone_eras, within=drop['eras'])
        era = {'eras': entry['eras'], 'conditions': drop['conditions'] + entry['conditions']}
        item['paths'].append({
            'npc_id': row['npc_id'], 'loottable_id': row['loottable_id'], 'lootdrop_id': row['lootdrop_id'],
            'multiplier': row['multiplier'], 'probability': row['probability'], 'droplimit': row['droplimit'],
            'mindrop': row['mindrop'], 'chance': row['chance'], 'item_multiplier': row['item_multiplier'],
            'minlevel': row['minlevel'], 'maxlevel': row['maxlevel'], 'lootdrop_era': drop, 'entry_era': entry,
            'era': era})
    for item in items.values():
        droppers = OrderedDict()
        for path in item['paths']:
            droppers.setdefault(path['npc_id'], []).append(path['era'])
        for npc_id, eras in droppers.items():
            npc = by_npc[npc_id]
            item['npcs'].append({'id': npc_id, 'name': npc['name'], 'helper': npc['helper'],
                                 'era': union_era(eras, zone_eras)})
    return list(items.values())


def _ground_spawns(cursor, zone_id, zone_eras):
    rows = _rows(cursor, """SELECT gs.id, gs.max_x, gs.max_y, gs.max_z, gs.min_x, gs.min_y, gs.max_allowed,
                                   gs.comment, gs.respawn_timer, gs.min_expansion, gs.max_expansion,
                                   gs.content_flags, gs.content_flags_disabled,
                                   i.id AS item_id, i.Name AS name, i.icon
                            FROM ground_spawns gs JOIN items i ON i.id = gs.item
                            WHERE gs.zoneid = %s ORDER BY i.Name, gs.id""", [zone_id])
    result = []
    for row in rows:
        y = sorted({coordinate(row['min_y']), coordinate(row['max_y'])})
        x = sorted({coordinate(row['min_x']), coordinate(row['max_x'])})
        result.append({'id': row['id'], 'item_id': row['item_id'], 'name': row['name'], 'icon': row['icon'],
                       'y': y, 'x': x, 'z': coordinate(row['max_z']),
                       'center': (coordinate((row['min_y'] + row['max_y']) / 2),
                                  coordinate((row['min_x'] + row['max_x']) / 2), coordinate(row['max_z'])),
                       'raw': {k: row[k] for k in ('min_x', 'max_x', 'min_y', 'max_y', 'max_z')},
                       'max_allowed': row['max_allowed'], 'respawn_timer': row['respawn_timer'],
                       'respawn': duration(int(row['respawn_timer'] or 0) / 1000), 'comment': row['comment'],
                       'era': row_era(row['min_expansion'], row['max_expansion'], row['content_flags'],
                                      row['content_flags_disabled'], zone_eras)})
    return result


def _merchants(cursor, spawn_points, spawn_rows, zone_eras):
    """NPCs with a merchant list, once each, with where they spawn and what their list sells."""
    merchant_npcs = {row['npc_id']: row for row in spawn_rows if row['merchant_id'] and row['merchant_id'] > 0}
    if not merchant_npcs:
        return []
    merchants = OrderedDict()
    for point in spawn_points:
        for entry in point['entries']:
            row = merchant_npcs.get(entry['id'])
            if row is None:
                continue
            merchant = merchants.setdefault(entry['id'], {
                'id': entry['id'], 'name': row['name'], 'race': row['race'], 'class': row['npc_class'],
                'gender': row['gender'], 'merchant_id': row['merchant_id'], 'helper': entry['helper'],
                'locations': [], 'inventory': []})
            merchant['locations'].append({'spawn2_id': point['id'], 'loc': point['loc'], 'era': entry['era']})
    merchant_ids = sorted({m['merchant_id'] for m in merchants.values()})
    stock = _rows(cursor, f"""SELECT ml.merchantid, ml.slot, i.id, i.Name AS name, i.icon, ml.min_expansion,
                                     ml.max_expansion, ml.content_flags, ml.content_flags_disabled
                              FROM merchantlist ml JOIN items i ON i.id = ml.item
                              WHERE ml.merchantid IN ({_placeholders(merchant_ids)})
                              ORDER BY ml.merchantid, ml.slot""", merchant_ids)
    by_list = {}
    for row in stock:
        by_list.setdefault(row['merchantid'], []).append(
            {'id': row['id'], 'name': row['name'], 'icon': row['icon'], 'slot': row['slot'],
             'era': row_era(row['min_expansion'], row['max_expansion'], row['content_flags'],
                            row['content_flags_disabled'], zone_eras)})
    for merchant in merchants.values():
        merchant['inventory'] = by_list.get(merchant['merchant_id'], [])
    return sorted(merchants.values(), key=lambda m: (m['name'].lower().lstrip('#_'), m['id']))


def _era_dicts(data):
    """Every era the zone's rows carry (for the content flags they name)."""
    for key in ('exits', 'ground_spawns', 'fishing', 'forage'):
        for row in data[key]:
            yield row['era']
    for point in data['spawn_points']:
        yield point['era']
        for entry in point['entries']:
            yield entry['era']
    for item in data['items']:
        for path in item['paths']:
            yield path['era']
    for merchant in data['merchants']:
        for stocked in merchant['inventory']:
            yield stocked['era']


def _content_flags(cursor, data):
    """The TAKP content flags the zone's rows name, with the content_flags table's row for each (its note)."""
    names = set()
    for era in _era_dicts(data):
        for condition in era['conditions']:
            names.update(condition['on'] + condition['off'])
    if not names:
        return []
    names = sorted(names)
    rows = {row['flag_name']: row for row in _rows(
        cursor, f"""SELECT flag_name, enabled, notes FROM content_flags
                    WHERE flag_name IN ({_placeholders(names)})""", names)}
    return [{'name': name, 'enabled': rows[name]['enabled'] if name in rows else None,
             'notes': (rows[name]['notes'] or '').strip() if name in rows else None} for name in names]


def _note_flags(data):
    """Each flag condition gets 'notes' ({flag: TAKP's note}), for the flag's hover on the page."""
    notes = {flag['name']: flag['notes'] or '' for flag in data['content_flags']}
    eras = list(_era_dicts(data)) + [npc['era'] for npc in data['npcs']]
    for era in eras:
        for condition in era['conditions']:
            condition['notes'] = {n: notes.get(n, '') for n in condition['on'] + condition['off']}


# -- what a page shows -----------------------------------------------------------------------------------------

def without_helpers(data):
    """
    The zone's data without its helper NPCs (races 127 and 240): the page hides them unless asked (?helpers=1). The
    cached data itself keeps them.
    """
    shown = dict(data)
    shown['npcs'] = [n for n in data['npcs'] if not n['helper']]
    shown['spawn_points'] = []
    for point in data['spawn_points']:
        if point['helper_only']:
            continue
        if any(e['helper'] for e in point['entries']):
            point = dict(point, entries=[e for e in point['entries'] if not e['helper']],
                         npc_ids=[e['id'] for e in point['entries'] if not e['helper']])
        shown['spawn_points'].append(point)
    shown['items'] = []
    for item in data['items']:
        npcs = [n for n in item['npcs'] if not n['helper']]
        if npcs:
            shown['items'].append(item if len(npcs) == len(item['npcs']) else dict(item, npcs=npcs))
    shown['merchants'] = [m for m in data['merchants'] if not m['helper']]
    return shown


# -- caching ---------------------------------------------------------------------------------------------------

def game_tables_stamp():
    """
    A short digest of the game tables' CREATE_TIME and UPDATE_TIME (information_schema), cached STAMP_SECONDS, with
    the generation `refresh_zone_pages` moves on.
    """
    stamp = cache.get(STAMP_KEY)
    if stamp is None:
        with connections[GAME_DB].cursor() as cursor:
            cursor.execute(f"""SELECT TABLE_NAME, CREATE_TIME, UPDATE_TIME FROM information_schema.TABLES
                               WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ({_placeholders(GAME_TABLES)})
                               ORDER BY TABLE_NAME""", list(GAME_TABLES))
            tables = cursor.fetchall()
        stamp = hashlib.md5(repr(tables).encode()).hexdigest()[:12]
        cache.set(STAMP_KEY, stamp, STAMP_SECONDS)
    generation = cache.get(GENERATION_KEY) or 0
    return f'{generation}-{stamp}'


def cache_key(short_name):
    # short names compare without case in the zone table, so every spelling of one shares its cache entry
    return f'zones:reference:{SCHEMA}:{short_name.lower()}:{game_tables_stamp()}:{map_files_stamp(short_name)}'


_MISSING = {'missing': True}


def get_zone_reference(short_name):
    """The zone's game data from the cache, building it when the cache lacks it; None for an unknown zone."""
    key = cache_key(short_name)
    data = cache.get(key)
    if data is None:
        data = build_zone_reference(short_name) or _MISSING
        if not data.get('missing'):
            data['cache_key'] = key  # the page caches its rendered game data sections under it too
        cache.set(key, data, CACHE_SECONDS)
    return None if data.get('missing') else data


def new_generation():
    """Every zone's cached data is left behind: the next request for a zone builds it again."""
    generation = (cache.get(GENERATION_KEY) or 0) + 1
    cache.set(GENERATION_KEY, generation, None)
    cache.delete(STAMP_KEY)
    return generation
