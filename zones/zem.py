"""
Zone experience modifiers (ZEM): the values a TAKP server uses, by era, and the sourced values the site records for
other servers (zones.models.ZoneExperienceModifier).

TAKP's values come from its source, zone/exp.cpp Mob::GetBaseEXP, read at EQMacEmu/Server commit
c905527b09e5681e77b209fadaf12531e13e7cde (2026-12-23; exp.cpp last changed in 14f816cc, 2026-09-26):

- The ZEM is the zone table's zone_exp_multiplier (× 100 in the formula), or 0.75 when that is negative (lines
  47-50).
- With rule Expansion:UseExperienceExpansionSetting on (its default, common/ruletypes.h line 444) and Planes of
  Power not enabled, exp.cpp sets the ZEM of some zones by zone ID instead (lines 52-141): a base value from
  Classic to Luclin, replaced by the Velious list once Velious is enabled, then by the Luclin list once Luclin is.
  Its comments mark the Paludal Caverns value ("Not Confirm - Luclin era", line 93) and the whole Luclin list
  ("Not confirmed - Needs more info", line 125) as unconfirmed.
- Not ZEM, but in the same formula: a hot zone adds rule Zone:HotZoneBonus (0.75, ruletypes.h line 152) to it
  (lines 144-146); below level 6 a ZEM under 1.00 counts as 1.14 (lines 148-151, whose comment
  says "It's either 100 or 114, not sure"); rule AlKabor:ServerExpBonus (on by default, ruletypes.h line 172)
  multiplies experience by 1.2 (lines 155-158).

Era numbers are TAKP's (0 Classic to 4 Planes of Power). Zone IDs are TAKP's Zones:: constants
(common/eq_constants.h); the short name of each is in the comment.
"""
from decimal import Decimal

from common.expansion import ERA_SHORT_NAMES

SOURCE_FILE = 'zone/exp.cpp'
SOURCE_COMMIT = 'c905527b09e5681e77b209fadaf12531e13e7cde'
SOURCE_COMMIT_SHORT = SOURCE_COMMIT[:7]
SOURCE_REPO = 'EQMacEmu/Server'
SOURCE_LINES = '47-141'
RULE = 'Expansion:UseExperienceExpansionSetting'
ERAS_BEFORE_POP = (0, 1, 2, 3)  # the eras exp.cpp's lists apply in
DEFAULT_ZEM = Decimal('0.75')  # a negative zone_exp_multiplier (exp.cpp line 47)

# "Base ZEM from Classic to Luclin" (exp.cpp lines 53-95): zone ID -> ZEM × 100
BASE = {
    36: 80,  # befallen
    17: 80,  # blackburrow
    6: 80,  # highkeep
    44: 80,  # najena
    45: 80,  # qcat
    11: 80,  # runnyeye
    31: 80,  # soldunga
    48: 80,  # cazicthule
    65: 80,  # guktop
    59: 80,  # mistmoore
    58: 80,  # crushbone
    63: 80,  # unrest
    39: 80,  # hole
    74: 80,  # kerraridge
    101: 80,  # warrens
    91: 80,  # skyfire
    104: 85,  # dalnir
    88: 85,  # kaesora
    97: 85,  # kurn
    107: 85,  # nurga
    81: 85,  # droga
    29: 100,  # halas
    8: 100,  # freportn
    2: 100,  # qeynos2
    49: 100,  # oggok
    60: 100,  # kaladima
    67: 100,  # kaladimb
    85: 100,  # lakeofillomen
    156: 115,  # paludal: "Not Confirm - Luclin era"
}
BASE_UNCONFIRMED = {156}

# "Velious Era ZEM modification" (exp.cpp lines 97-123), when Velious is enabled
VELIOUS = {
    85: 75,  # lakeofillomen
    36: 90,  # befallen
    44: 90,  # najena
    73: 90,  # permafrost
    31: 90,  # soldunga
    18: 90,  # paw
    65: 90,  # guktop
    45: 96,  # qcat
    11: 96,  # runnyeye
    74: 96,  # kerraridge
    81: 96,  # droga
    107: 96,  # nurga
    39: 100,  # hole
    88: 100,  # kaesora
}

# "Luclin era ZEM modification. Not confirmed - Needs more info" (exp.cpp lines 125-141), when Luclin is enabled
LUCLIN = {zone_id: 115 for zone_id in (17, 36, 45, 11, 31, 65, 58, 63, 101, 104, 97)}

LISTED = set(BASE) | set(VELIOUS) | set(LUCLIN)


def _multiplier(percent):
    return (Decimal(percent) / 100).quantize(Decimal('0.01'))


def table_value(zone_exp_multiplier):
    """The zone table's ZEM as exp.cpp reads it."""
    value = Decimal(str(zone_exp_multiplier if zone_exp_multiplier is not None else -1))
    return DEFAULT_ZEM if value < 0 else value.quantize(Decimal('0.01'))


def takp_era_value(zone_id, zone_exp_multiplier, era):
    """
    The ZEM a TAKP server with the era rule on uses in an era before Planes of Power: (value, line, unconfirmed), the
    line being exp.cpp's for the value, or None where the zone table's value is used.
    """
    value, line, unconfirmed = table_value(zone_exp_multiplier), None, False
    if zone_id in BASE:
        value, line, unconfirmed = _multiplier(BASE[zone_id]), '53-95', zone_id in BASE_UNCONFIRMED
    if era >= 2 and zone_id in VELIOUS:
        value, line, unconfirmed = _multiplier(VELIOUS[zone_id]), '97-123', False
    if era >= 3 and zone_id in LUCLIN:
        value, line, unconfirmed = _multiplier(LUCLIN[zone_id]), '125-141', True
    return value, line, unconfirmed


def takp_zem(zone):
    """
    A zone's TAKP ZEM: {'table': the zone table's value, 'listed': whether exp.cpp sets it by era, 'eras': [{'era',
    'name', 'value', 'line', 'unconfirmed', 'open'}] for Classic to Luclin with the rule on}. 'open' is False for eras
    before the zone's own expansion, when a player can't zone in (zone/zoning.cpp).
    """
    zone_id, expansion = int(zone['zoneidnumber']), zone.get('expansion')
    result = {'table': table_value(zone['zone_exp_multiplier']), 'listed': zone_id in LISTED, 'eras': []}
    for era in ERAS_BEFORE_POP:
        value, line, unconfirmed = takp_era_value(zone_id, zone['zone_exp_multiplier'], era)
        result['eras'].append({'era': era, 'name': ERA_SHORT_NAMES[era], 'value': value, 'line': line,
                               'unconfirmed': unconfirmed,
                               'open': expansion is None or era >= int(expansion)})
    result['differs'] = any(e['open'] and e['value'] != result['table'] for e in result['eras'])
    result['unconfirmed'] = any(e['open'] and e['unconfirmed'] for e in result['eras'])
    return result
