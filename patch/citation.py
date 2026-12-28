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


def page_url(patch_message) -> str:
    """The page's permanent address, from SITE_URL rather than whichever host the request came in on."""
    return settings.SITE_URL.rstrip('/') + patch_message.get_absolute_url()


def citations(patch_message, accessed: datetime.date | None = None) -> dict[str, str]:
    """Chicago (bibliography) and BibTeX citations of a patch message's page on this site."""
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
    if day:
        fields.append(('note', f'{{Patch message dated {_long_date(day)}}}'))
    bibtex = '\n'.join([f'@misc{{everquest-patch-{patch_message.slug},',
                        *(f'  {name:<12} = {value},' for name, value in fields), '}'])
    return {'chicago': chicago, 'bibtex': bibtex}
