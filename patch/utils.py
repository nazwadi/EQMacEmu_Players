"""Helpers for reading patch messages outside the patch app's own pages."""
import calendar
import datetime
import re


def patch_day(patch_date: datetime.datetime) -> datetime.date:
    """
    The calendar day a patch belongs to.

    Patch dates are stored as midnight UTC, so converting them to the site's time zone (as the |date filter
    does) moves them to the evening before. Read the day in UTC instead.
    """
    return patch_date.astimezone(datetime.timezone.utc).date()


def plain_text(text: str) -> str:
    """
    A patch message's text on one line, without its typed emphasis.

    body_plaintext keeps the original messages' typed markers (** Highlights **, ### headings, - bullets),
    which read as noise in a one-line summary or excerpt.
    """
    text = re.sub(r"(?m)^\s*[-•]\s+|[*#_]{2,}|\*", " ", text or "")
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# Titles and addresses (migration 0020 holds a frozen copy of these rules)
# ---------------------------------------------------------------------------

_MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
_MONTHS['dcember'] = 12  # typo present in the archive
_MONTH_PAT = '|'.join(sorted(_MONTHS, key=len, reverse=True))
_MONTH_DATE_RE = re.compile(
    rf'\b(?P<month>{_MONTH_PAT})\.?\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(?P<year>\d{{4}}))?',
    re.IGNORECASE)
_NUMERIC_DATE_RE = re.compile(r'\b(?P<a>\d{1,2})/(?P<b>\d{1,2})/(?P<c>\d{2,4})\b')


def long_date(day: datetime.date) -> str:
    """April 29, 1999"""
    return f'{calendar.month_name[day.month]} {day.day}, {day.year}'


def title_from_header(header: str, day: datetime.date) -> str:
    """
    A patch message's title from its header line, for a message dated day: the header with its date
    written as that day, "Month D, YYYY" ("1/05/99 12:30pm" becomes "January 5, 1999 12:30pm", "December
    1st, 2016" becomes "December 1, 2016"). Words around the date stay as written; a comma after a date
    without its year becomes two spaces ("April 14th, Noon" becomes "April 14, 1999  Noon"). Just the day
    when there's no header line, and the day before the header when it has no date.
    """
    header = (header or '').strip()
    if not header:
        return long_date(day)
    m = _MONTH_DATE_RE.search(header) or _NUMERIC_DATE_RE.search(header)
    if m is None:
        return f'{long_date(day)}  {header}'
    rest = header[m.end():]
    if rest.startswith(','):
        rest = rest.lstrip(' ,')
        rest = f'  {rest}' if rest else ''
    return f'{header[:m.start()]}{long_date(day)}{rest}'


def date_slug(day: datetime.date, number: int) -> str:
    """A patch message's address: its day and its number that day, 1999-04-29-2."""
    return f'{day:%Y-%m-%d}-{number}'


def next_date_slug(day: datetime.date) -> tuple[str, int]:
    """
    The address and number for another patch message on day: one past the day's highest number, skipping
    any address in use or kept as a redirect, since an address once used is never given out again.
    """
    from django.db.models import Max
    from .models import PatchMessage, PatchSlugRedirect

    start = datetime.datetime.combine(day, datetime.time(), tzinfo=datetime.timezone.utc)
    on_day = PatchMessage.objects.filter(patch_date__gte=start, patch_date__lt=start + datetime.timedelta(days=1))
    number = (on_day.aggregate(n=Max('patch_number_this_date'))['n'] or 0) + 1
    prefix = f'{day:%Y-%m-%d}-'
    taken = set(PatchMessage.objects.filter(slug__startswith=prefix).values_list('slug', flat=True))
    taken |= set(PatchSlugRedirect.objects.filter(old_slug__startswith=prefix).values_list('old_slug', flat=True))
    while date_slug(day, number) in taken:
        number += 1
    return date_slug(day, number), number


def source_key(name: str) -> str:
    """
    A source page's address part for a source's name: its words in lower case joined by hyphens, with dots,
    colons and slashes read as breaks between words ("Usenet: alt.games.everquest" is
    usenet-alt-games-everquest). SourceProfile gives a new profile its key this way, once; the key is stored
    and never made again from the name, so renaming a source keeps its address.
    """
    from django.utils.text import slugify
    return slugify(re.sub(r'[.:/]', ' ', name or '')) or 'source'


# Hosts whose pages a patch message's text is commonly found on, and the source name each gets
URL_SOURCES = [
    ('forums.daybreakgames.com', 'Daybreak Games forums'),
    ('allakhazam.com', 'Allakhazam'),
]


def source_name_for(url: str) -> str:
    """The source name for a page a message was found on: a known site's name, otherwise the page's host."""
    from urllib.parse import urlsplit

    host = urlsplit(url or '').hostname or ''
    for known, name in URL_SOURCES:
        if host == known or host.endswith('.' + known):
            return name
    return host.removeprefix('www.')
