"""Filters that turn zone ids and short names into zone names."""
from django import template
from common.constants import ZONE_ID_TO_SHORT, ZONE_SHORT_TO_LONG

register = template.Library()


@register.filter(name='zone_short_to_long')
def zone_short_to_long(value):
    return ZONE_SHORT_TO_LONG[value] if value in ZONE_SHORT_TO_LONG else "Unknown" + str(value)


@register.filter(name='zone_filter')
def zone_filter(value, arg):
    """
    Converts a zone_id to a zone's long name or short name (common.constants, from TAKP's zone table)

    :param value: The zone_id piped to the filter
    :param arg: "long" if the zone's long name is desired, defaults to the zone's short name
    :return: a zone's long name or short name, or "Unknown"
    """
    short_name = ZONE_ID_TO_SHORT.get(value)
    if short_name is None:
        return "Unknown"
    if arg == "long":
        return ZONE_SHORT_TO_LONG.get(short_name, "Unknown")
    return short_name
