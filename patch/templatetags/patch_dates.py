"""
Showing patch dates as the messages give them.

A patch message's date and time are stored as written in the message, in a UTC field. The |date filter
converts a stored datetime to the site's time zone first, which puts a message dated December 8 on
December 7. Pass patch dates through |as_written before |date:

    {% load patch_dates %}
    {{ patch.patch_date|as_written|date:"M j, Y" }}
"""
import datetime
import re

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


# A time as a header writes it: 7:00am, 3:00 pm, 7pm, 9:00 p.m. PST, Noon
_HEADER_TIME = re.compile(r'\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)(?:\s+(?:[ECMP][SD]T))?|\bnoon\b|\bmidnight\b',
                          re.IGNORECASE)


@register.filter
def header_time(header):
    """
    The time the message's header gives, as it writes it ('7:00am', 'Noon'), or '' if it gives none. Lists show
    this, not the stored time reformatted (07:00), which reads as more exact than the message is.
    """
    found = _HEADER_TIME.search(header or '')
    return found.group(0) if found else ''


# What a message's date is, for the mark beside it in lists: only when it's known (date_basis)
BASIS_MARKS = {'posted': ('posted', 'Dated the day the message was posted'),
               'live': ('went live', 'Dated the day the change went live')}


@register.filter
def has_date_marks(messages) -> bool:
    """Whether any of the messages has a marked date (posted or went live), so its list needs the key to the marks."""
    return any(getattr(m, 'date_basis', None) in BASIS_MARKS for m in messages or [])


@register.inclusion_tag('patch/includes/date_basis_mark.html')
def date_basis_mark(basis):
    """A small mark saying whether the date is the day the message was posted or the day the change went live."""
    mark = BASIS_MARKS.get(basis)
    return {'label': mark[0], 'title': mark[1]} if mark else {}
