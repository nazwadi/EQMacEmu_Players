"""Ready-to-copy citations for a patch message's page."""
import datetime
import json
import re

from django.conf import settings
from django.utils import timezone
from django.utils.safestring import mark_safe

from .utils import patch_day

_BIBTEX_SPECIAL = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '&': r'\&', '%': r'\%', '$': r'\$',
                   '#': r'\#', '_': r'\_', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
_BIBTEX_MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()


def _long_date(day: datetime.date) -> str:
    return f'{day:%B} {day.day}, {day.year}'


def _bibtex_text(text: str) -> str:
    return ''.join(_BIBTEX_SPECIAL.get(ch, ch) for ch in text)


def site_url(path: str) -> str:
    """A path's full address on this site, from SITE_URL rather than whichever host the request came in on."""
    return settings.SITE_URL.rstrip('/') + path


def breadcrumbs(*trail) -> str:
    """
    A page's place in the archive as schema.org BreadcrumbList JSON-LD, for search results' address line: each
    (name, path) pair in order, from the archive's front page to the page itself. The trail matches the page's own
    back links. Returned ready for a <script type="application/ld+json">: <, > and & are escaped, so no text in
    it can close the script element.
    """
    data = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': at, 'name': name, 'item': site_url(path)}
        for at, (name, path) in enumerate(trail, start=1)]}
    text = json.dumps(data, ensure_ascii=False)
    return mark_safe(text.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'))


def page_url(patch_message) -> str:
    """The page's permanent address, from SITE_URL rather than whichever host the request came in on."""
    return site_url(patch_message.get_absolute_url())


def kind_of(patch_message) -> str:
    """What the message is, for a citation: 'Patch message', or its type (Hotfix, News, Developer post...)."""
    from .models import PATCH_TYPE_LABELS

    patch_type = getattr(patch_message, 'patch_type', 'patch') or 'patch'
    if patch_type == 'patch':
        return 'Patch message'
    return PATCH_TYPE_LABELS.get(patch_type, 'Message').capitalize()


def corrected_day(patch_message) -> datetime.date | None:
    """The day, in the site's time zone, the message's text was last corrected; None if no correction is recorded."""
    corrected = getattr(patch_message, 'text_corrected_at', None)
    return timezone.localdate(corrected) if corrected else None


# How a citation says what the message's date is, by its date basis; nothing is said when the basis isn't known
DATE_BASIS_WORDS = {'posted': 'the day it was posted', 'live': 'the day the change went live'}


def source_clause(patch_message) -> str:
    """
    Where the text comes from, as far as the archive knows: 'earliest known copy: <source>' (with the language it
    was translated from), or '' when no source is credited. The credited source is the earliest copy found, not
    necessarily where the text was first published, and the citation says only that.
    """
    if getattr(patch_message, 'pk', 0) is None:
        return ''  # not saved, so no sources to read
    source = getattr(patch_message, 'credited_source', None)
    if not source:
        return ''
    clause = f'earliest known copy: {source.name}'
    if getattr(source, 'translated_from', ''):
        clause += f', translated from {source.translated_from}'
    return clause


def citations(patch_message, accessed: datetime.date | None = None) -> dict[str, str]:
    """
    Chicago (bibliography) and BibTeX citations of a message's page on this site. Each says what the message is (a
    patch message, or its type: a context item is never called a patch message), its date (and what the date is,
    when that's known), the source credited as its earliest known copy and, when one is recorded, the day its text
    was last corrected.
    """
    accessed = accessed or timezone.localdate()
    url = page_url(patch_message)
    site = settings.SITE_NAME
    title = re.sub(r'\s+', ' ', patch_message.title).strip()
    day = patch_day(patch_message.patch_date) if patch_message.patch_date else None

    described = kind_of(patch_message)
    if day:
        described += f' dated {_long_date(day)}'
        basis = DATE_BASIS_WORDS.get(getattr(patch_message, 'date_basis', ''))
        if basis:
            described += f', {basis}'
    about = [described] + [clause for clause in [source_clause(patch_message)] if clause]
    if corrected_day(patch_message):
        about.append(f'text last corrected {_long_date(corrected_day(patch_message))}')
    chicago = f'“{title}.” {"; ".join(about)}. {site}. Accessed {_long_date(accessed)}. {url}.'

    # BibTeX fields in order; the month is a bare BibTeX macro (apr), every other value is braced.
    fields = [('title', '{{' + _bibtex_text(title) + '}}'), ('howpublished', '{' + _bibtex_text(site) + '}')]
    if day:
        fields += [('year', f'{{{day.year}}}'), ('month', _BIBTEX_MONTHS[day.month - 1])]
    fields += [('url', f'{{{url}}}'), ('urldate', f'{{{accessed.isoformat()}}}')]
    fields.append(('note', '{' + _bibtex_text('; '.join(about)) + '}'))
    bibtex = '\n'.join([f'@misc{{everquest-patch-{patch_message.slug},',
                        *(f'  {name:<12} = {value},' for name, value in fields), '}'])
    return {'chicago': chicago, 'bibtex': bibtex}
