"""Ready-to-copy citations for a patch message's page."""
import datetime

from django.conf import settings
from django.utils import timezone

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


def citations(patch_message, accessed: datetime.date | None = None) -> dict[str, str]:
    """
    Chicago (bibliography) and BibTeX citations of a message's page on this site. The BibTeX note says what the
    message is (a patch message, or its type: a context item is never called a patch message) and, when one is
    recorded, the day its text was last corrected.
    """
    accessed = accessed or timezone.localdate()
    url = page_url(patch_message)
    site = settings.SITE_NAME
    title = patch_message.title.strip()
    day = patch_day(patch_message.patch_date) if patch_message.patch_date else None

    published = f' {_long_date(day)}.' if day else ''
    chicago = f'“{title}.” {site}.{published} Accessed {_long_date(accessed)}. {url}.'

    # BibTeX fields in order; the month is a bare BibTeX macro (apr), every other value is braced.
    fields = [('title', '{{' + _bibtex_text(title) + '}}'), ('howpublished', '{' + _bibtex_text(site) + '}')]
    if day:
        fields += [('year', f'{{{day.year}}}'), ('month', _BIBTEX_MONTHS[day.month - 1])]
    fields += [('url', f'{{{url}}}'), ('urldate', f'{{{accessed.isoformat()}}}')]
    note = [f'{kind_of(patch_message)} dated {_long_date(day)}'] if day else [kind_of(patch_message)]
    if corrected_day(patch_message):
        note.append(f'text last corrected {_long_date(corrected_day(patch_message))}')
    if day or len(note) > 1:
        fields.append(('note', '{' + _bibtex_text('; '.join(note)) + '}'))
    bibtex = '\n'.join([f'@misc{{everquest-patch-{patch_message.slug},',
                        *(f'  {name:<12} = {value},' for name, value in fields), '}'])
    return {'chicago': chicago, 'bibtex': bibtex}
