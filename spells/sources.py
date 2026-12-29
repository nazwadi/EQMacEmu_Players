"""
Where a spell comes from: a scroll, an AA, a discipline, an item, another spell, or NPCs.

Derived from the TAKP game database, plus the spell IDs the TAKP server hardcodes.
"""
from django.db import connections

# Client::UseDiscipline (zone/effects.cpp) casts these; the database doesn't mark them.
DISCIPLINE_SPELL_IDS = frozenset(list(range(4498, 4521)) + [4585, 4586, 4587] + list(range(4670, 4679)))

# Skill-activated class abilities: SPELL_LAY_ON_HANDS and SPELL_HARM_TOUCH (common/spdat.h).
CLASS_ABILITY_SPELL_IDS = frozenset({87, 88})

# Dire Charm casts a class-specific spell instead of its aa_actions spell (zone/aa.cpp).
AA_EXTRA_SPELL_IDS = frozenset({2759, 2760, 2761})

# Resurrection sickness, applied by the server after a rez: SPELL_RESURRECTION_EFFECTS/_EFFECT.
TRIGGERED_EXTRA_SPELL_IDS = frozenset({756, 757})

# NPC-only spells the server casts directly: SPELL_NPC_HARM_TOUCH.
NPC_EXTRA_SPELL_IDS = frozenset({929})

# Spell effects whose base value is another spell to cast (common/spdat.h):
# SE_WeaponProc, SE_RangedProc, SE_CastOnFadeEffect. SE_DivineSave keeps its spell in base2.
TRIGGER_BASE_EFFECTS = (85, 201, 289)
TRIGGER_LIMIT_EFFECTS = (232,)

TRAP_TYPE_DEBUFF = 0  # trapTypeDebuff (zone/trap.h): effectvalue is the spell cast

ITEM_TYPE_SPELL = 20  # ItemTypeSpell (common/item_data.h), "spells and tomes": scrolleffect is the spell

# key: (label, tooltip, CSS class from spells/css/spell_sources.css), in display order
SOURCES = {
    "scroll": ("Scroll", "Learned from a spell scroll that merchants, drops, recipes or quests hand out",
               "spell-source-scroll"),
    "aa": ("AA", "Cast by an alternate advancement ability", "spell-source-aa"),
    "discipline": ("Discipline", "Used with /discipline", "spell-source-discipline"),
    "ability": ("Ability", "Class ability (Lay on Hands, Harm Touch)", "spell-source-ability"),
    "item": ("Item", "Item click, worn, proc or focus effect", "spell-source-item"),
    "triggered": ("Triggered", "Cast by another spell or event: a proc, recourse, fade or resurrection effect", "spell-source-triggered"),
    "npc": ("NPC only", "Only cast by NPCs or traps", "spell-source-npc"),
}
PLAYER_SOURCES = ("scroll", "aa", "discipline", "ability", "item")


def _ids(cursor, sql, params):
    cursor.execute(sql, params)
    return {row[0] for row in cursor.fetchall()}


def scroll_items(spell_ids):
    """
    Map each spell ID that has a spell scroll to its scrolls, [(item_id, item_name), ...] by item ID.

    Spells with no scroll are left out.
    """
    spell_ids = sorted(set(spell_ids))
    if not spell_ids:
        return {}
    marks = ", ".join(["%s"] * len(spell_ids))
    cursor = connections["game_database"].cursor()
    cursor.execute(f"SELECT scrolleffect, id, Name FROM items WHERE itemtype = {ITEM_TYPE_SPELL} "
                   f"AND scrolleffect IN ({marks}) ORDER BY id", spell_ids)
    scrolls = {}
    for spell_id, item_id, item_name in cursor.fetchall():
        scrolls.setdefault(spell_id, []).append((item_id, item_name))
    return scrolls


def spell_sources(spell_ids, scroll_spell_ids=None):
    """
    Map each spell ID to its source keys, in SOURCES order.

    "npc" is only given when no player source applies. Spells with no known
    source (GM, test and quest-scripted spells) map to an empty list.

    "scroll" needs something in the game to hand a scroll out, or a quest to reward one (spells/scroll_eras.py); a
    scroll item alone isn't enough. scroll_spell_ids: those spells, when the caller already has them.
    """
    spell_ids = sorted(set(spell_ids))
    if not spell_ids:
        return {}
    marks = ", ".join(["%s"] * len(spell_ids))
    cursor = connections["game_database"].cursor()

    if scroll_spell_ids is None:
        from spells.scroll_eras import scroll_eras
        scroll_spell_ids = set(scroll_eras(spell_ids))
    found = {
        "scroll": set(scroll_spell_ids) & set(spell_ids),
        "aa": _ids(cursor, f"SELECT spell_id FROM aa_actions WHERE spell_id IN ({marks}) "
                           f"UNION SELECT spellid FROM altadv_vars WHERE spellid IN ({marks})", spell_ids * 2)
              | (AA_EXTRA_SPELL_IDS & set(spell_ids)),
        "discipline": DISCIPLINE_SPELL_IDS & set(spell_ids),
        "ability": CLASS_ABILITY_SPELL_IDS & set(spell_ids),
        "item": _ids(cursor, " UNION ".join(f"SELECT {col} FROM items WHERE {col} IN ({marks})"
                                            for col in ("clickeffect", "worneffect", "proceffect", "focuseffect")),
                     spell_ids * 4),
        "npc": _ids(cursor, f"SELECT spellid FROM npc_spells_entries WHERE spellid IN ({marks}) "
                            + "".join(f"UNION SELECT {col} FROM npc_spells WHERE {col} IN ({marks}) "
                                      for col in ("attack_proc", "range_proc", "defensive_proc"))
                            + f"UNION SELECT effectvalue FROM traps WHERE effect = {TRAP_TYPE_DEBUFF} "
                              f"AND effectvalue IN ({marks})", spell_ids * 5)
               | (NPC_EXTRA_SPELL_IDS & set(spell_ids)),
    }

    # Spells cast by another spell's effect or recourse link
    slots = range(1, 13)
    columns = ", ".join(f"effectid{i}, effect_base_value{i}, effect_limit_value{i}" for i in slots)
    effects = TRIGGER_BASE_EFFECTS + TRIGGER_LIMIT_EFFECTS
    cursor.execute(f"SELECT id, RecourseLink, {columns} FROM spells_new WHERE RecourseLink > 0 OR "
                   + " OR ".join(f"effectid{i} IN ({', '.join(map(str, effects))})" for i in slots))
    triggered = set(TRIGGERED_EXTRA_SPELL_IDS)
    for row in cursor.fetchall():
        source_id, recourse, values = row[0], row[1], row[2:]
        if recourse:
            triggered.add(recourse)
        for i in range(0, len(values), 3):
            effect, base, limit = values[i:i + 3]
            target = base if effect in TRIGGER_BASE_EFFECTS else limit if effect in TRIGGER_LIMIT_EFFECTS else 0
            if target > 0 and target != source_id:
                triggered.add(target)
    found["triggered"] = triggered & set(spell_ids)

    result = {}
    for spell_id in spell_ids:
        keys = [key for key in SOURCES if key != "npc" and spell_id in found[key]]
        if spell_id in found["npc"] and not any(key in PLAYER_SOURCES for key in keys):
            keys.append("npc")
        result[spell_id] = keys
    return result
