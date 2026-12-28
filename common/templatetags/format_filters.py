"""General-purpose formatting filters (yes/no, timestamps and durations, arithmetic, splitting) and the define tag."""
import datetime

from django import template

register = template.Library()


@register.filter(name='yes_no')
def yes_no(value):
    return "yes" if value == 1 else "no"


@register.filter(name='from_timestamp')
def from_timestamp(value):
    """
    Turn a Unix timestamp into a datetime.

    TAKP stores these as unsigned ints that default to 0 when never set (character_data.last_login,
    discovered_items.discovered_date, account.time_creation), so 0 renders blank instead of as 1970.
    """
    return datetime.datetime.fromtimestamp(value) if value else ""


@register.filter(name='time_played')
def time_played(value):
    return datetime.timedelta(seconds=value)


@register.filter(name="datetime_delta")
def datetime_delta(value):
    return datetime.timedelta(seconds=value) if value else value


@register.filter(name="datetime_from_timestamp")
def datetime_from_timestamp(value):
    return from_timestamp(value)


@register.filter(name="multiply")
def multiply(value, arg):
    return value * arg


@register.filter(name="split")
def split(value, arg):
    return value.split(arg)


@register.simple_tag
def define(value=None):
    return value
