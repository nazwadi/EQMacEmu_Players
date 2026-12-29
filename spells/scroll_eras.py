"""
When a spell's scroll can be had, and how that was worked out: the Scroll source on spell pages.

A scroll item existing in the game database proves nothing. A scroll counts as a source only where something hands it
out, and its era is worked out from the game data, for TAKP's eras (Classic to the Planes of Power) only:

- Dated sources: a merchant or a loot drop of an NPC with a spawn point, a tradeskill recipe, a ground spawn, fishing,
  foraging, or starting items. Each row on the way carries an era range (min_expansion, max_expansion; -1 is no
  limit), and a spawn's zone has its expansion (zone.expansion: a player can't zone in before it). A source's era
  starts at the latest of those starts and ends at the earliest of those ends; a source whose range is empty never
  happens. The scroll's era is the earliest any source starts.
- Quest rewards (spells/quest_rewards.py): the game data records no era for a quest. The era shown is inferred from
  the zone of the script's folder and is always labelled as inferred.

With a ServerContent (the visitor or the site filters to the server's expansion), a source counts only if the server's
content filter keeps every row on its way (common/expansion.py ServerContent.filter_sql, the server's
ContentFilterCriteria) and its zone is open.

The rules follow the server source: starting items for players are gm = 0 (SharedDatabase::SetStartingItems,
common/shareddb.cpp); recipes need tradeskill_recipe.enabled (zone/tradeskills.cpp).
"""
from dataclasses import dataclass, field

from django.db import connections

from common.expansion import EXPANSION_FILTER_MAX, PLANES_OF_POWER
from spells.quest_rewards import quest_rewards, script_npcs, script_zone
from spells.sources import ITEM_TYPE_SPELL

ERA_NAMES = {0: 'Classic', 1: 'Kunark', 2: 'Velious', 3: 'Luclin', 4: 'PoP'}
ERA_LONG_NAMES = {0: 'Classic', 1: 'The Ruins of Kunark', 2: 'The Scars of Velious', 3: 'The Shadows of Luclin',
                  4: 'The Planes of Power'}

KIND_LABELS = {
    'merchant': 'Sold by', 'loot': 'Drops from', 'scripted merchant': 'Sold by (spawned by a script)',
    'scripted loot': 'Drops from (spawned by a script)', 'recipe': 'Made with the recipe', 'ground': 'Ground spawn',
    'fishing': 'Fished', 'forage': 'Foraged', 'starting': 'Starting item',
}


def era_name(era):
    """'Kunark' for 1; None for an era past TAKP's (a zone.expansion of 99 means none is set)."""
    return ERA_NAMES.get(era)


@dataclass
class Evidence:
    """One dated way to get the scroll."""
    kind: str  # a KIND_LABELS key
    ref_id: int  # the NPC's or recipe's id, or None
    name: str  # NPC name, recipe name or ''
    zone: str  # zone short name or ''
    zone_name: str  # zone long name or ''
    start: int  # era it starts in
    end: int  # last era (EXPANSION_FILTER_MAX: no end)

    @property
    def label(self):
        return KIND_LABELS[self.kind]

    @property
    def url(self):
        """The NPC's or recipe's page, or None."""
        from django.urls import reverse
        if self.ref_id is None:
            return None
        return reverse('recipes:view', args=[self.ref_id]) if self.kind == 'recipe' else reverse('npcs:view', args=[self.ref_id])

    @property
    def start_name(self):
        return era_name(self.start)

    @property
    def end_name(self):
        return era_name(self.end) if self.end < PLANES_OF_POWER else None


@dataclass
class QuestReward:
    script: str  # path in the quests repository
    zone: str  # short name, or '' for a script outside a zone folder
    zone_name: str
    zone_era: int  # the zone's expansion, or None


@dataclass
class ScrollEra:
    """A spell's Scroll source."""
    start: int = None  # earliest era a dated source starts in, or None
    evidence: list = field(default_factory=list)  # [Evidence], filled only when asked for
    quests: list = field(default_factory=list)  # [QuestReward], when no dated source is known

    @property
    def dated(self):
        return self.start is not None

    @property
    def start_name(self):
        return era_name(self.start)

    @property
    def inferred_era(self):
        """The earliest era of the quest zones: inferred, not recorded."""
        eras = [q.zone_era for q in self.quests if q.zone_era is not None and q.zone_era <= PLANES_OF_POWER]
        return min(eras) if eras else None

    @property
    def inferred_era_name(self):
        return era_name(self.inferred_era)

    @property
    def inferred_zone_name(self):
        """The zone the inferred era comes from: the first quest zone with that era."""
        era = self.inferred_era
        return next((q.zone_name for q in self.quests if q.zone_era == era), None) if era is not None else None

    @property
    def tooltip(self):
        if self.dated:
            return f"Learned from a spell scroll, from {ERA_LONG_NAMES.get(self.start, 'an unknown era')}. " \
                   "See the spell's page for how this was dated."
        if self.inferred_era is not None:
            return f"A quest reward. The game data doesn't date quests; {self.inferred_zone_name} suggests " \
                   f"{ERA_LONG_NAMES[self.inferred_era]} (inferred)."
        return "A quest reward. The game data doesn't date quests."


def _start(*columns):
    """SQL: the latest of the given era starts; -1 (no limit) and other negatives count as Classic."""
    return f"GREATEST(0, {', '.join(columns)})"


def _end(*columns):
    """SQL: the earliest of the given era ends; -1 (no limit) counts as no end."""
    ends = [f"IF({c} < 0, {EXPANSION_FILTER_MAX}, {c})" for c in columns]
    return ends[0] if len(ends) == 1 else f"LEAST({', '.join(ends)})"


# kind: (FROM ... WHERE ..., item column, name column, zone short-name column, zone long-name column,
#        start columns, end columns, row tables the content filter applies to, zone table alias or None)
# {J} is the join: STRAIGHT_JOIN for a few scrolls, which keeps MariaDB starting from the scroll's own rows (npc_types
# has no index on merchant_id or loottable_id; any other order takes about a second for one spell instead of tens of
# milliseconds), and plain JOIN for many, where MariaDB's own plan is faster (seconds instead of minutes).
SMALL_LOOKUP = 20
_SPAWN = ("{J} spawnentry se ON se.npcID = nt.id "
          "{J} spawn2 s2 ON s2.spawngroupID = se.spawngroupID "
          "{J} zone z ON z.short_name = s2.zone")
# An NPC with no spawn point counts when a script in its zone names it (quest_rewards.script_npcs), which is how scripts
# spawn it. Like the NPC search, its zone comes from its id (zone number * 1000 + n); it has no spawn rows to limit its era
_SCRIPTED = ("{J} zone z ON z.zoneidnumber = FLOOR(nt.id / 1000) "
             "WHERE NOT EXISTS (SELECT 1 FROM spawnentry nse WHERE nse.npcID = nt.id)")
_MERCHANT_FROM = "FROM merchantlist ml {J} npc_types nt ON nt.merchant_id = ml.merchantid AND nt.merchant_id > 0 "
_LOOT_FROM = ("FROM lootdrop_entries lde {J} lootdrop ld ON ld.id = lde.lootdrop_id "
              "{J} loottable_entries lte ON lte.lootdrop_id = lde.lootdrop_id "
              "{J} loottable lt ON lt.id = lte.loottable_id "
              "{J} npc_types nt ON nt.loottable_id = lt.id ")
_KINDS = {
    'merchant': (f"FROM merchantlist ml {{J}} npc_types nt ON nt.merchant_id = ml.merchantid "
                 f"AND nt.merchant_id > 0 "
                 f"{_SPAWN} WHERE 1 = 1",
                 'ml.item', 'nt.name', 'z.short_name', 'z.long_name',
                 ('ml.min_expansion', 'se.min_expansion', 's2.min_expansion', 'z.expansion'),
                 ('ml.max_expansion', 'se.max_expansion', 's2.max_expansion'), ('ml', 'se', 's2'), 'z'),
    'loot': (f"FROM lootdrop_entries lde {{J}} lootdrop ld ON ld.id = lde.lootdrop_id "
             f"{{J}} loottable_entries lte ON lte.lootdrop_id = lde.lootdrop_id "
             f"{{J}} loottable lt ON lt.id = lte.loottable_id "
             f"{{J}} npc_types nt ON nt.loottable_id = lt.id "
             f"{_SPAWN} WHERE 1 = 1",
             'lde.item_id', 'nt.name', 'z.short_name', 'z.long_name',
             ('lde.min_expansion', 'ld.min_expansion', 'lt.min_expansion', 'se.min_expansion', 's2.min_expansion',
              'z.expansion'),
             ('lde.max_expansion', 'ld.max_expansion', 'lt.max_expansion', 'se.max_expansion', 's2.max_expansion'),
             ('lde', 'ld', 'lt', 'se', 's2'), 'z'),
    'scripted merchant': (_MERCHANT_FROM + _SCRIPTED,
                          'ml.item', 'nt.name', 'z.short_name', 'z.long_name', ('ml.min_expansion', 'z.expansion'),
                          ('ml.max_expansion',), ('ml',), 'z'),
    'scripted loot': (_LOOT_FROM + _SCRIPTED,
                      'lde.item_id', 'nt.name', 'z.short_name', 'z.long_name',
                      ('lde.min_expansion', 'ld.min_expansion', 'lt.min_expansion', 'z.expansion'),
                      ('lde.max_expansion', 'ld.max_expansion', 'lt.max_expansion'), ('lde', 'ld', 'lt'), 'z'),
    'recipe': ("FROM tradeskill_recipe_entries e JOIN tradeskill_recipe r ON r.id = e.recipe_id "
               "WHERE e.successcount > 0 AND r.enabled",
               'e.item_id', 'r.name', "''", "''", ('r.min_expansion',), ('r.max_expansion',), ('r',), None),
    'ground': ("FROM ground_spawns g JOIN zone z ON z.zoneidnumber = g.zoneid WHERE 1 = 1",
               'g.item', "''", 'z.short_name', 'z.long_name', ('g.min_expansion', 'z.expansion'),
               ('g.max_expansion',), ('g',), 'z'),
    'fishing': ("FROM fishing f JOIN zone z ON z.zoneidnumber = f.zoneid WHERE 1 = 1",
                'f.Itemid', "''", 'z.short_name', 'z.long_name', ('f.min_expansion', 'z.expansion'),
                ('f.max_expansion',), ('f',), 'z'),
    'forage': ("FROM forage f JOIN zone z ON z.zoneidnumber = f.zoneid WHERE 1 = 1",
               'f.Itemid', "''", 'z.short_name', 'z.long_name', ('f.min_expansion', 'z.expansion'),
               ('f.max_expansion',), ('f',), 'z'),
    'starting': ("FROM starting_items s WHERE s.gm = 0",
                 's.itemid', "''", "''", "''", ('s.min_expansion',), ('s.max_expansion',), ('s',), None),
}


_SCRIPTED_KINDS = ('scripted merchant', 'scripted loot')

# The column of each kind's linked row (NPC or recipe), for its page
_REF_COLUMNS = {'merchant': 'nt.id', 'loot': 'nt.id', 'scripted merchant': 'nt.id', 'scripted loot': 'nt.id',
                'recipe': 'r.id'}


def _query(kind, item_ids, content, detail):
    """Rows (item_id, start, end[, name, zone, zone_name]) of one kind of source, empty ranges left out."""
    from_where, item_col, name_col, zone_col, zone_name_col, starts, ends, tables, zone_alias = _KINDS[kind]
    from_where = from_where.replace('{J}', 'STRAIGHT_JOIN' if len(item_ids) <= SMALL_LOOKUP else 'JOIN')
    start, end = _start(*starts), _end(*ends)
    marks = ', '.join(['%s'] * len(item_ids))
    sql = f" {from_where} AND {item_col} IN ({marks}) AND {start} <= {end}"
    params = list(item_ids)
    if kind in _SCRIPTED_KINDS:
        npc_ids = sorted(script_npcs())
        if not npc_ids:
            return []
        sql += f" AND nt.id IN ({', '.join(['%s'] * len(npc_ids))})"
        params += npc_ids
    if content is not None:
        for table in tables:
            filter_sql, filter_params = content.filter_sql(table)
            sql += filter_sql
            params += filter_params
        if zone_alias:
            zone_sql, zone_params = content.zone_sql(zone_alias)
            sql += zone_sql
            params += zone_params
    if detail:
        ref = f"MIN({_REF_COLUMNS[kind]})" if kind in _REF_COLUMNS else "NULL"
        sql = (f"SELECT {item_col}, MIN({start}), MAX({end}), {name_col}, {zone_col}, {zone_name_col}, {ref}{sql} "
               f"GROUP BY {item_col}, {name_col}, {zone_col}, {zone_name_col}")
    else:
        sql = f"SELECT {item_col}, MIN({start}), MAX({end}){sql} GROUP BY {item_col}"
    with connections['game_database'].cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def _zones(short_names):
    if not short_names:
        return {}
    marks = ', '.join(['%s'] * len(short_names))
    with connections['game_database'].cursor() as cursor:
        cursor.execute(f"SELECT short_name, long_name, expansion FROM zone WHERE short_name IN ({marks})",
                       sorted(short_names))
        return {row[0]: (row[1], row[2]) for row in cursor.fetchall()}


CACHE_SECONDS = 3600


def _all_scroll_eras(content):
    """scroll_eras for every spell with a scroll, cached for CACHE_SECONDS (the game data rarely changes)."""
    from django.core.cache import cache
    from spells.quest_rewards import quest_source
    source = quest_source() or {}
    if content is None:
        scope = 'all'
    else:
        scope = (f"{content.expansion}:{content.max_level}:{','.join(content.flags_enabled)}:"
                 f"{','.join(content.flags_disabled)}")
    key = f"scroll_eras:v1:{source.get('commit')}:{scope}".replace(' ', '_')
    cached = cache.get(key)
    if cached is None:
        with connections['game_database'].cursor() as cursor:
            cursor.execute(f"SELECT DISTINCT scrolleffect FROM items WHERE itemtype = {ITEM_TYPE_SPELL} "
                           f"AND scrolleffect > 0")
            every = [row[0] for row in cursor.fetchall()]
        cached = _scroll_eras(every, content, detail=False)
        cache.set(key, cached, CACHE_SECONDS)
    return cached


def scroll_eras(spell_ids, content=None, detail=False):
    """
    {spell_id: ScrollEra} for the spells whose scroll something hands out (dated) or a quest rewards. Spells with a
    scroll nobody hands out, or no scroll, are left out: they have no Scroll source.

    :param content: a common.expansion.ServerContent to count only what the server's rules allow, or None for all
    :param detail: also list each dated source (for one spell's page; slower for many spells)
    """
    spell_ids = sorted(set(spell_ids))
    if not spell_ids:
        return {}
    if not detail and len(spell_ids) > SMALL_LOOKUP:
        everything = _all_scroll_eras(content)
        return {spell_id: everything[spell_id] for spell_id in spell_ids if spell_id in everything}
    return _scroll_eras(spell_ids, content, detail)


def _scroll_items(spell_ids):
    """{scroll item id: spell id} for the spells' scrolls."""
    marks = ', '.join(['%s'] * len(spell_ids))
    with connections['game_database'].cursor() as cursor:
        cursor.execute(f"SELECT id, scrolleffect FROM items WHERE itemtype = {ITEM_TYPE_SPELL} "
                       f"AND scrolleffect IN ({marks})", spell_ids)
        return dict(cursor.fetchall())


def _scroll_eras(spell_ids, content, detail):
    spell_of = _scroll_items(spell_ids)
    if not spell_of:
        return {}

    result = {}
    for kind in _KINDS:
        for row in _query(kind, list(spell_of), content, detail):
            item_id, start, end = row[0], int(row[1]), int(row[2])
            era = result.setdefault(spell_of[item_id], ScrollEra())
            era.start = start if era.start is None else min(era.start, start)
            if detail:
                era.evidence.append(Evidence(kind, row[6], row[3] or '', row[4] or '', row[5] or '', start, end))

    undated = {item_id: spell for item_id, spell in spell_of.items() if spell not in result}
    rewards = quest_rewards(undated)
    zones = _zones({script_zone(s) for scripts in rewards.values() for s in scripts} - {None})
    for item_id, scripts in rewards.items():
        era = result.setdefault(undated[item_id], ScrollEra())
        for script in scripts:
            zone = script_zone(script)
            zone_name, zone_era = zones.get(zone, ('', None)) if zone else ('', None)
            if content is not None and zone_era is not None and not content.allows_expansion(zone_era):
                continue
            era.quests.append(QuestReward(script, zone or '', zone_name, zone_era))
        if not era.quests:
            del result[undated[item_id]]

    for era in result.values():
        era.evidence.sort(key=lambda e: (e.start, e.kind not in ('merchant', 'scripted merchant'), e.zone_name, e.name))
        era.quests.sort(key=lambda q: (q.zone_era is None, q.zone_era or 0, q.script))
    return result
