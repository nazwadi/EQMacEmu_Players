import logging
import math
from django import template
from django.utils.html import format_html
from common.constants import BODY_TYPES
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
