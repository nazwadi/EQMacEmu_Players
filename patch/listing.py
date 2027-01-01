"""
The archive's listing pages: every message by year, by topic and by credited source, each at a fixed address
with no query string, so the Internet Archive and other crawlers can save the whole archive as plain pages.

Every one of these pages, the sitemap and the patch_archive_urls command read the messages through
listed_messages(), so changing which messages are listed is a change to that one function. It lists both
collections: each page is one table in date order, with context (news, press releases and developer posts) marked
in it beside patch history, and a button to hide the context rows (they all stay in the page, for crawlers).

A source's page is at /patch/source/<key>/, the key stored on its SourceProfile (made once, when the profile is
added, and never changed after). A source credited on a message with no profile has no page: links to it go to
the search page's ?source= filter instead, and sources_without_pages() names it (manage.py check --database
default reports it too).
"""
import datetime
from collections import Counter
from urllib.parse import urlencode

from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404
from django.urls import reverse

from .citation import breadcrumbs, site_url
from .models import CONTEXT, COLLECTION_RULE, PATCH_HISTORY, PatchMessage, PatchTag, SourceProfile, collection_of, \
    credited_source_field
from .tagging import current_topic_slug, is_retired
from .utils import patch_day


def listed_messages():
    """The messages the listing pages and the sitemap list, oldest first: both collections."""
    return PatchMessage.objects.order_by('patch_date', 'patch_number_this_date')


def collection_counts(rows) -> dict:
    """{'history': n, 'context': n} for listed rows (anything with a patch_type)."""
    collections = Counter(collection_of(row.patch_type) for row in rows)
    return {'history': collections[PATCH_HISTORY], 'context': collections[CONTEXT]}


def source_page_keys(names=None) -> dict:
    """{name: key} for the sources with a page: those with a SourceProfile (of these names, if given)."""
    profiles = SourceProfile.objects.all()
    if names is not None:
        profiles = profiles.filter(name__in=list(names))
    return dict(profiles.values_list('name', 'key'))


def source_link(name: str, key: str | None) -> str:
    """The address for a source's messages: its page if it has one, else the search page's filter for it."""
    if key:
        return reverse('patch:source', kwargs={'key': key})
    return f"{reverse('patch:index')}?{urlencode({'source': name})}"


def message_rows(messages):
    """
    The messages, as a list, with what a listing shows of each: title, date, type, and the name of the source
    credited (credited_name) with the address of its messages (credited_url: its page, or the search filter).
    """
    rows = list(messages.annotate(credited_name=credited_source_field('name'))
                .defer('body_markdown', 'body_plaintext', 'source_notes'))
    keys = source_page_keys({row.credited_name for row in rows if row.credited_name})
    for row in rows:
        row.credited_url = source_link(row.credited_name, keys.get(row.credited_name)) if row.credited_name else None
    return rows


def date_anchor(day) -> str:
    """The id of a date's first row on its year's page: d-1999-10-28."""
    return f'd-{day:%Y-%m-%d}'


def mark_dates(rows):
    """Give the first row of each date its date's id (anchor), so /patch/year/<year>/#d-<date> goes to it."""
    seen = set()
    for row in rows:
        anchor = date_anchor(patch_day(row.patch_date))
        row.anchor = anchor if anchor not in seen else ''
        seen.add(anchor)
    return rows


def month_anchor(day) -> str:
    """The id of a month's heading on its year's page: m-1999-10."""
    return f'm-{day:%Y-%m}'


def group_by_month(rows) -> list:
    """[{'anchor', 'name', 'month', 'rows'}, ...]: a year's rows (in date order) under their months, for month headings."""
    months = []
    for row in rows:
        day = patch_day(row.patch_date)
        anchor = month_anchor(day)
        if not months or months[-1]['anchor'] != anchor:
            months.append({'anchor': anchor, 'name': f'{day:%B} {day.year}', 'month': f'{day:%B}', 'rows': []})
        months[-1]['rows'].append(row)
    return months


# EverQuest's release, marked on its year's page so messages dated before it aren't read as live patches. The date
# comes from a message in the archive, quoted beside the mark: it is shown only while that message is on the site
# (an operator's database without it shows no mark, rather than an unsourced claim). Messages before the date aren't
# labelled beta: only their dates are known to be before release.
RELEASE = {
    'day': datetime.date(1999, 3, 16),
    'source_slug': '2007-03-14-1',
    'source_quote': 'On March 16, 2007, EverQuest will celebrate its 8th Anniversary.',
}


def release_mark():
    """RELEASE with its source message (as 'source'), or None if that message isn't on the site."""
    source = PatchMessage.objects.filter(slug=RELEASE['source_slug']).only('slug', 'title').first()
    return {**RELEASE, 'source': source} if source else None


def mark_release(rows, mark):
    """Mark the first row dated on or after the release (row.release_mark), when the release falls among these rows
    (there are rows before it): the listing shows the release line just above that row."""
    if not mark:
        return rows
    before = False
    for row in rows:
        row.release_mark = None
        on_or_after = patch_day(row.patch_date) >= mark['day']
        if on_or_after and before:
            row.release_mark = mark
            break
        before = before or not on_or_after
    return rows


# ---------------------------------------------------------------------------
# What the pages list
# ---------------------------------------------------------------------------

def listed_years():
    """
    [{'year': 1999, 'count': 120, 'history': 112, 'context': 8}, ...]: each year with a listed message, oldest
    first, with how many it has in all and in each collection.
    """
    counts, history = Counter(), Counter()
    for year, patch_type in listed_messages().values_list('patch_year', 'patch_type'):
        counts[year] += 1
        history[year] += collection_of(patch_type) == PATCH_HISTORY
    return [{'year': year, 'count': counts[year], 'history': history[year], 'context': counts[year] - history[year]}
            for year in sorted(counts)]


def listed_tags():
    """The topic tags of the listed messages, by name, each with a count: how many listed messages have it."""
    counts = Counter(listed_messages().filter(tags__isnull=False).values_list('tags', flat=True))
    tags = list(PatchTag.objects.filter(pk__in=counts).order_by('name'))
    for tag in tags:
        tag.count = counts[tag.pk]
    return tags


def listed_sources():
    """
    [{'key', 'name', 'count'}, ...]: each source credited on a listed message, most messages first. key is its
    page's key, or None if it has no page (no SourceProfile of that name).
    """
    counts = Counter(listed_messages().annotate(credited=credited_source_field('name'))
                     .exclude(credited__isnull=True).values_list('credited', flat=True))
    keys = source_page_keys(counts)
    return sorted(({'key': keys.get(name), 'name': name, 'count': n} for name, n in counts.items()),
                  key=lambda row: (-row['count'], row['name'].lower()))


def sources_without_pages() -> list:
    """The names of sources credited on listed messages that have no SourceProfile, so no page of their own."""
    return sorted((row['name'] for row in listed_sources() if not row['key']), key=str.lower)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def years(request):
    """Every year with its number of messages, each linking to its year's page."""
    rows = listed_years()
    mark = release_mark()
    if mark:
        mark['before'] = listed_messages().filter(
            patch_date__lt=datetime.datetime.combine(mark['day'], datetime.time(0), tzinfo=datetime.timezone.utc)
        ).count()
    return render(request, 'patch/years.html', {
        'years': rows, 'total': sum(r['count'] for r in rows), 'history': sum(r['history'] for r in rows),
        'context': sum(r['context'] for r in rows), 'canonical_url': site_url(reverse('patch:years')),
        'breadcrumbs': breadcrumbs(('Patch Archive', reverse('patch:index')), ('All years', reverse('patch:years'))),
        'release': mark,
    })


def listing_page(request, context: dict):
    """A listing page: one table of its messages, both collections, with how many of each it has, the years it
    covers (to jump by, on topic and source pages), and its download links' query (the export takes the same filter)."""
    rows = context['patch_messages']
    return render(request, 'patch/listing.html', {
        **context, 'counts': collection_counts(rows), 'collection_rule': COLLECTION_RULE,
        'listed_years': sorted({row.patch_year for row in rows if getattr(row, 'patch_year', None)}),
        'export_query': urlencode(context['export_filter']),
    })


def year(request, year: int):
    """Every message of one year, oldest first, with links to the years before and after."""
    year = int(year)
    known = [row['year'] for row in listed_years()]
    if year not in known:
        raise Http404('No patch messages are listed for this year.')
    at = known.index(year)
    rows = mark_release(mark_dates(message_rows(listed_messages().filter(patch_year=year))), release_mark())
    return listing_page(request, {
        'kind': 'year',
        'heading': f'Patch messages from {year}',
        'search_title': f'EverQuest Patch Notes from {year}',
        'description': f'Every EverQuest patch message from {year} in the archive, with the news, press releases '
                       f'and developer posts kept as context, in date order.',
        'patch_messages': rows,
        'months': group_by_month(rows),
        'year': year,
        'prev_year': known[at - 1] if at > 0 else None,
        'next_year': known[at + 1] if at + 1 < len(known) else None,
        'canonical_url': site_url(reverse('patch:year', kwargs={'year': year})),
        'breadcrumbs': breadcrumbs(('Patch Archive', reverse('patch:index')), ('All years', reverse('patch:years')),
                                   (str(year), reverse('patch:year', kwargs={'year': year}))),
        'export_filter': {'start_date': f'{year}-01-01', 'end_date': f'{year}-12-31'},
    })


def topic(request, slug: str):
    """Every message with one topic tag, oldest first, under a heading for each year."""
    if is_retired(slug):  # a topic retired in 0086: its address moved for good to the topics page
        return redirect('patch:topics', permanent=True)
    patch_tag = get_object_or_404(PatchTag, slug=slug)
    return listing_page(request, {
        'kind': 'tag',
        'heading': f'Patch messages on {patch_tag.name}',
        'search_title': f'EverQuest {patch_tag.name} Patch Notes',
        'description': f'Every EverQuest patch message in the archive with the topic {patch_tag.name}, with the '
                       f'context messages that have it, in date order.',
        'patch_messages': message_rows(listed_messages().filter(tags=patch_tag)),
        'tag': patch_tag,
        'canonical_url': site_url(reverse('patch:topic', kwargs={'slug': patch_tag.slug})),
        'breadcrumbs': breadcrumbs(('Patch Archive', reverse('patch:index')),
                                   (patch_tag.name, reverse('patch:topic', kwargs={'slug': patch_tag.slug}))),
        'export_filter': {'tag': patch_tag.slug},
    })


def source(request, key: str):
    """Every message credited to one source (the first source it lists), oldest first, by year."""
    profile = SourceProfile.objects.filter(key=key).first()
    if profile is None:
        raise Http404('No source has this address.')
    name = profile.name
    messages = message_rows(listed_messages().annotate(credited=credited_source_field('name'))
                            .filter(credited=name))
    if not messages:  # a profile of a source no listed message credits, such as one listed only as a copy
        raise Http404('No listed message credits this source.')
    return listing_page(request, {
        'kind': 'source',
        'heading': f'Patch messages credited to {name}',
        'search_title': f'EverQuest Patch Notes Found on {name}',
        'description': f'Every EverQuest patch message in the archive credited to {name}, the earliest known '
                       f'copy of its text, with the context messages credited to it, in date order.',
        'patch_messages': messages,
        'source_name': name,
        'profile': profile,  # what the source is, and its site
        'canonical_url': site_url(reverse('patch:source', kwargs={'key': profile.key})),
        'breadcrumbs': breadcrumbs(('Patch Archive', reverse('patch:index')),
                                   (name, reverse('patch:source', kwargs={'key': profile.key}))),
        'export_filter': {'source': name},
    })


def topic_root(request):
    """/patch/topic/ has no page of its own: the topics page lists every topic."""
    return redirect('patch:topics')


def tag_root(request):
    """/patch/tag/, the topics' first address: moved for good to the topics page."""
    return redirect('patch:topics', permanent=True)


def tag_moved(request, slug: str):
    """
    /patch/tag/<slug>/, a topic's first address: moved for good to /patch/topic/<slug>/, with its new slug, or to
    the topics page for a topic since retired.
    """
    if is_retired(slug):
        return redirect('patch:topics', permanent=True)
    return redirect('patch:topic', slug=current_topic_slug(slug), permanent=True)


def source_root(request):
    """/patch/source/ has no page of its own: the coverage page's sources table lists every source."""
    return redirect(reverse('patch:coverage') + '#sources')
