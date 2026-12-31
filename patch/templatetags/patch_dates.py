"""
Showing patch dates as the messages give them.

A patch message's date and time are stored as written in the message, in a UTC field. The |date filter
converts a stored datetime to the site's time zone first, which puts a message dated December 8 on
December 7. Pass patch dates through |as_written before |date:

    {% load patch_dates %}
    {{ patch.patch_date|as_written|date:"M j, Y" }}
"""
import datetime

from django import template

register = template.Library()


@register.filter
def as_written(value):
    """The stored date and time without a time zone, so |date shows them unconverted."""
    if isinstance(value, datetime.datetime) and value.tzinfo is not None:
        return value.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return value


@register.filter
def written_iso(value):
    """The date as the message gives it, in ISO 8601 with no time zone: 1999-10-28T07:00 when it gives a time,
    1999-10-28 when it gives only a day (stored as midnight). No message states a time zone, so none is claimed."""
    if not isinstance(value, datetime.datetime):
        return value.isoformat() if isinstance(value, datetime.date) else ''
    value = as_written(value)
    if value.time() == datetime.time(0, 0):
        return value.date().isoformat()
    return value.strftime('%Y-%m-%dT%H:%M')
