import logging
import math
from django import template
from django.utils.html import format_html
from common.constants import BODY_TYPES
from common.constants import RACES
from npcs.abilities import get_ability_by_id

register = template.Library()

logger = logging.getLogger(__name__)


@register.filter(name='body_type')
def body_type(value: int) -> str:
    return BODY_TYPES.get(value, 'Unknown')


@register.filter(name='copper_to_coins')
def copper_to_coins(value: int) -> str:
    """Convert a raw copper value to a formatted PP/GP/SP/CP string."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        return '0 cp'
    pp = math.floor(value / 1000)
    gp = math.floor((value % 1000) / 100)
    sp = math.floor((value % 100) / 10)
    cp = value % 10
    parts = []
    if pp:
        parts.append(f'{pp} pp')
    if gp:
        parts.append(f'{gp} gp')
    if sp:
        parts.append(f'{sp} sp')
    if cp or not parts:
        parts.append(f'{cp} cp')
    return ' '.join(parts)


# Special abilities that are defined in TAKP but never used by its zone server
# (6 Triple Attack, 40 Chase Distance), so listing them on a page would mislead players.
_IGNORED_BY_SERVER = {6, 40}


@register.filter(name="npc_special_ability")
def npc_special_ability(values):
    """Convert NPC special ability codes into HTML for human consumption"""
    if values is None:
        return ''

    result = []
    for entry in values.split('^'):
        codes = [c.strip() for c in entry.split(',')]
        if len(codes) < 2:
            # Empty column, stray '^', or malformed entry: TAKP ignores these
            continue

        try:
            code, value = int(codes[0]), int(codes[1])
        except ValueError:
            logger.warning("Malformed NPC special ability %r", entry)
            continue

        if value == 0:
            # TAKP treats level 0 as disabled
            continue

        if code in _IGNORED_BY_SERVER:
            continue

        ability = get_ability_by_id(code)
        if ability is None:
            logger.warning("Unknown NPC special ability id %d in %r", code, entry)
            continue

        result.append(format_html(
            '<button class="ability-button npc_special_ability list-group-item list-group-item-action '
            'd-inline-flex align-items-center gap-2" data-ability-id="{}" type="button">{}</button>',
            ability.id, ability.name,
        ))
    return ''.join(result)


@register.filter(name='clean_name')
def clean_name(value):
    """
    Remove underscores and prepended # from NPC names. A name of underscores alone (TAKP's untargetable
    NPCs, body type 11, which the game shows with no name) reads "(no name)" rather than a blank link.
    """
    if value:
        value = value.replace('_', ' ').replace('#', '')
        return value if value.strip() else '(no name)'
    return value


@register.filter(name='npc_class')
def npc_class(value):
    classes = {
        0: 'Soldier',
        1: 'Warrior',
        2: 'Cleric',
        3: 'Paladin',
        4: 'Ranger',
        5: 'Shadowknight',
        6: 'Druid',
        7: 'Monk',
        8: 'Bard',
        9: 'Rogue',
        10: 'Shaman',
        11: 'Necromancer',
        12: 'Wizard',
        13: 'Magician',
        14: 'Enchanter',
        15: 'Beastlord',
        16: 'Berserker',
        17: 'Banker',
        18: 'Unknown18',
        19: 'Unknown19',
        20: 'Warrior GM',
        21: 'Cleric GM',
        22: 'Paladin GM',
        23: 'Ranger GM',
        24: 'Shadowknight GM',
        25: 'Druid GM',
        26: 'Monk GM',
        27: 'Bard GM',
        28: 'Rogue GM',
        29: 'Shaman GM',
        30: 'Necromancer GM',
        31: 'Wizard GM',
        32: 'Magician GM',
        33: 'Enchanter GM',
        34: 'Beastlord GM',
        35: 'Berserker GM',
        36: 'Unknown36',
        37: 'Unknown37',
        38: 'Unknown38',
        39: 'Unknown39',
        40: 'Banker',
        41: 'Shopkeeper'
    }
    return classes[value] if value in classes else "Unknown"


@register.filter(name="npc_race")
def npc_race(value):
    return RACES[value] if value in RACES else value
