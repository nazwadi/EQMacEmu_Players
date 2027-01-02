import csv
import json
from django.http import HttpResponse, HttpResponsePermanentRedirect, StreamingHttpResponse
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.db import connection
from django.db.models import Prefetch, Q
from django.utils.html import escape
from django.utils.text import slugify
from types import SimpleNamespace
from urllib.parse import urlencode
from django.utils.safestring import mark_safe
import re
from itertools import groupby
from django.db.models import Count, Max, Min
from django.contrib import messages
from django.db.models.functions import TruncMonth

from .templatetags.patch_dates import as_written, written_iso
from .models import (COLLECTION_RULE, CONTEXT, DATE_BASIS_CHOICES, PATCH_HISTORY, PATCH_TYPE_LABELS, SEARCH_LABELS, KnownMissingMessage, PatchMessage,
                     PatchSlugRedirect, PatchSource, PatchTag, SourceProfile, EXPANSION_CHOICES, collection_of,
                     credited_source_field)
from .models import Comment, MessageImport, SourceArtifact
from .artifact_pages import visible_artifacts
from datetime import datetime, timedelta, timezone as dt_timezone
from .forms import CommentForm
from .citation import breadcrumbs, citations, page_url, site_url
from .sections import heading_lines
from .listing import (date_anchor, listed_messages, listed_sources, listed_tags, listed_years, message_rows,
                      source_link, source_page_keys)
from .search import NO_SOURCE, TRANSLATED, search_patches, source_filter
from .tagging import PATCH_TAGS, current_topic_slug, is_retired, tag_exception_words, tag_keywords
from .text_hash import CANONICAL_RULE
from .utils import patch_day



def highlight_text(text, highlighter):
    """Text with the searched words and phrases wrapped in highlight spans, escaped for HTML."""
    if not text:
        return ''
    if highlighter is None:
        return escape(text)
    parts, last = [], 0
    for m in highlighter.finditer(text):
        parts.append(escape(text[last:m.start()]))
        parts.append(f'<span class="search-highlight">{escape(m.group())}</span>')
        last = m.end()
    parts.append(escape(text[last:]))
    return mark_safe(''.join(parts))


def excerpt(content, highlighter, before=40, after=220):
    """About 260 characters of content around the first match (or from the start), cut at spaces."""
    m = highlighter.search(content) if highlighter else None
    if m is None:
        return content[:before + after] + (' ...' if len(content) > before + after else '')
    start = max(0, m.start() - before)
    end = min(len(content), m.start() + after)
    if start > 0:
        start = content.find(' ', start) + 1
    if end < len(content):
        end = content.rfind(' ', 0, end)
    return ('... ' if start > 0 else '') + content[start:end] + (' ...' if end < len(content) else '')


def process_search_results(results, query):
    """Search results with their title and an excerpt highlighted (when there are words), their type's label,
    and a link to their credited source's messages."""
    patterns = query.highlight_patterns() if query else []
    highlighter = re.compile('|'.join(f'(?:{p})' for p in patterns), re.IGNORECASE) if patterns else None
    keys = source_page_keys({r['source_name'] for r in results if r.get('source_name')})
    processed = []
    for result in results:
        row = dict(result)
        if query:
            row['title_highlighted'] = highlight_text(result['title'], highlighter)
            if result['body_plaintext']:
                row['content_preview'] = highlight_text(excerpt(result['body_plaintext'], highlighter), highlighter)
        row['type_label'] = PATCH_TYPE_LABELS.get(result['patch_type'], result['patch_type'])
        if result.get('source_name'):
            row['source_url'] = source_link(result['source_name'], keys.get(result['source_name']))
        processed.append(row)
    return processed


def topics(request):
    """The topics page: how topic tags are assigned, and the words each looks for."""
    keywords, exceptions = tag_keywords(), tag_exception_words()
    counts = dict(PatchTag.objects.annotate(n=Count('patches')).values_list('slug', 'n'))
    return render(request, 'patch/topics.html', {
        # has_page: whether the topic's tag exists, so its page at /patch/topic/<slug>/ does
        'topics': [{'slug': slug, 'name': name, 'keywords': keywords.get(slug, []), 'count': counts.get(slug, 0),
                    'exceptions': exceptions.get(slug, []), 'has_page': slug in counts}
                   for slug, name in PATCH_TAGS],
        'total': PatchMessage.objects.count(),
    })


# The patch notes page's scope parameter: which collection it lists and searches. Patch history unless asked.
SCOPES = {'history': PATCH_HISTORY, 'context': CONTEXT, 'all': None}
SORTS = ('date', 'oldest', 'relevance')  # newest first, oldest first, best match
SCOPE_CHOICES = [('history', 'Patch history'), ('context', 'Context'), ('all', 'Both')]
DEFAULT_SCOPE = 'history'
# An export's collection parameter: both collections unless asked, as exports always were
EXPORT_COLLECTIONS = {'history': PATCH_HISTORY, 'context': CONTEXT}
EXPORT_NAMES = {None: 'everquest-patches', PATCH_HISTORY: 'everquest-patch-history', CONTEXT: 'everquest-context'}


def join_queries(*queries: str) -> str:
    """Query strings joined with &, leaving out the empty ones."""
    return '&'.join(q for q in queries if q)


def read_scope(value: str) -> str:
    """The scope an address asks for: 'history', 'context' or 'all'; patch history for anything else."""
    return value if value in SCOPES else DEFAULT_SCOPE


def export_collection(value: str) -> str | None:
    """The collection an export asks for: PATCH_HISTORY, CONTEXT, or None (both) for anything else."""
    return EXPORT_COLLECTIONS.get((value or '').strip())


GAP_DAYS = 35  # a gap longer than five weeks between messages is listed on the coverage page


def coverage(request):
    """
    The coverage page: messages per month, long gaps, messages known to be missing, and the sources.

    The months, the gaps and the counts with them are of patch history (patches, hotfixes and change notices);
    context (news, press releases and developer posts) is counted beside them, apart, and missing context is
    listed apart from missing patch history. The sources and dates sections count every message, as the source
    pages list both collections.
    """
    import calendar
    from collections import Counter
    from datetime import date

    dated = [(patch_day(d), collection_of(t)) for d, t in PatchMessage.objects.values_list('patch_date', 'patch_type')]
    days = sorted(day for day, collection in dated if collection == PATCH_HISTORY)
    context_years = Counter(day.year for day, collection in dated if collection == CONTEXT)
    all_years = [day.year for day, _ in dated]
    counts = Counter((d.year, d.month) for d in days)
    peak = max(counts.values(), default=0)

    def level(n):
        """0 for none, then 1-4 by quarters of the busiest month, so the shading has a few clear steps."""
        return 0 if not n else min(4, 1 + (4 * (n - 1)) // peak)

    grid = []
    year_pages = {row['year'] for row in listed_years()}  # the years with a page of their own
    for year in range(min(all_years), max(all_years) + 1) if all_years else []:
        months = []
        for month in range(1, 13):
            n = counts.get((year, month), 0)
            months.append({'month': month, 'name': calendar.month_name[month], 'count': n, 'level': level(n),
                           'start': date(year, month, 1),
                           'end': date(year, month, calendar.monthrange(year, month)[1])})
        grid.append({'year': year, 'months': months, 'total': sum(m['count'] for m in months),
                     'context': context_years.get(year, 0), 'has_page': year in year_pages,
                     'start': date(year, 1, 1), 'end': date(year, 12, 31)})
    missing = list(KnownMissingMessage.objects.all())
    missing_history = [m for m in missing if m.collection == PATCH_HISTORY]
    gaps = [{'after': a, 'before': b, 'days': (b - a).days,
             'missing': sum(1 for m in missing_history if m.date and a < m.date < b)}
            for a, b in zip(days, days[1:]) if (b - a).days > GAP_DAYS]

    total = len(days)
    all_total = len(dated)
    # Each source, with how many messages credit it and how many more it has a copy of.
    credited = dict(credited_source_counts())
    copies = Counter(name for name, _ in set(PatchSource.objects.filter(position__gt=0)
                                             .values_list('name', 'patch_message_id')))
    profiles = {p.name: p for p in SourceProfile.objects.all()}
    pages = {row['name']: row['key'] for row in listed_sources()}  # the sources with a page of their own
    sources = sorted(({'source_name': name, 'n': credited.get(name, 0), 'copies': copies.get(name, 0),
                       'profile': profiles.get(name), 'key': pages.get(name)}
                      for name in set(credited) | set(copies)),
                     key=lambda row: (-row['n'], -row['copies'], row['source_name']))
    basis = dict(PatchMessage.objects.values_list('date_basis').annotate(n=Count('id')))
    return render(request, 'patch/coverage.html', {
        'grid': grid,
        'month_names': [calendar.month_abbr[m] for m in range(1, 13)],
        'gaps': gaps,
        'gap_days': GAP_DAYS,
        'missing': missing_history,
        'missing_context': [m for m in missing if m.collection == CONTEXT],
        'total': total,
        'context_total': all_total - total,
        'all_total': all_total,
        'collection_rule': COLLECTION_RULE,
        'first_day': days[0] if days else None,
        'last_day': days[-1] if days else None,
        'sources': sources,
        'unsourced': all_total - sum(credited.values()),
        'basis': [{'key': key, 'label': label, 'count': basis.get(key, 0)} for key, label in DATE_BASIS_CHOICES],
        'translated': (PatchMessage.objects.annotate(credited_language=credited_source_field('translated_from'))
                       .exclude(credited_language__isnull=True).exclude(credited_language='').count()),
        'with_copies': PatchMessage.objects.filter(sources__position__gt=0).distinct().count(),
        'with_other_dates': PatchMessage.objects.filter(date_claims__isnull=False).distinct().count(),
        'with_versions': PatchMessage.objects.filter(variant_of__isnull=False).count(),
        'checksum_rule': CANONICAL_RULE,
        'published_artifacts': SourceArtifact.objects.filter(published=True).count(),
    })


def credited_source_counts(collection: str | None = None):
    """
    (name, number of messages credited to it) for each source credited on a message, most messages first: of one
    collection (PATCH_HISTORY or CONTEXT), or of both for None.
    """
    from collections import Counter
    credited = Counter(PatchMessage.objects.in_collection(collection).annotate(credited=credited_source_field('name'))
                       .exclude(credited__isnull=True).values_list('credited', flat=True))
    return sorted(credited.items(), key=lambda item: (-item[1], item[0].lower()))


def moved_patch(slug: str, view_name: str):
    """A permanent redirect to the patch message that used to have this slug; 404 if none did."""
    earlier = PatchSlugRedirect.objects.select_related('patch_message').filter(old_slug=slug).first()
    if earlier is None:
        raise Http404('No patch message has this address.')
    return redirect(view_name, slug=earlier.patch_message.slug, permanent=True)


def date_range():
    """The first and last days with a patch message, as YYYY-MM-DD, for the search form's date pickers."""
    span = PatchMessage.objects.aggregate(first=Min('patch_date'), last=Max('patch_date'))
    if span['first'] is None:
        return {'first': '', 'last': ''}
    return {
        'first': span['first'].astimezone(dt_timezone.utc).strftime('%Y-%m-%d'),
        'last': span['last'].astimezone(dt_timezone.utc).strftime('%Y-%m-%d'),
    }


def day_asked(search_query: str) -> dict | None:
    """For words that are a date (1999-10-28), where that day is in the archive: {'day', 'url', 'found'}, found
    being whether any message is dated that day (its row on the year page) or not (the year page's month)."""
    match = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', search_query.strip())
    if not match:
        return None
    try:
        day = datetime(*map(int, match.groups()))
    except ValueError:
        return None
    if not PatchMessage.objects.filter(patch_year=day.year).exists():
        return {'day': day, 'url': '', 'found': False}
    found = bool(search_patches('', search_query, search_query).rows)
    url = reverse('patch:year', kwargs={'year': day.year})
    return {'day': day, 'found': found, 'url': url + f'#d-{day:%Y-%m-%d}' if found else url}


def with_scope(get, scope: str) -> str:
    """The same search's query string in another collection."""
    query = get.copy()
    query['scope'] = scope
    return query.urlencode()


def results_heading(search_query: str, scope: str, source: str, copy: str, topic_name: str) -> str:
    """The results page's heading and title when it has no search words: what the list is, as "Patch history
    messages with no source yet" ('' when there are words, which head the page themselves)."""
    if search_query:
        return ''
    noun = {'history': 'Patch history messages', 'context': 'Context messages'}.get(scope, 'Messages')
    parts = []
    if topic_name:
        parts.append(f'on {topic_name}')
    if source == NO_SOURCE:
        parts.append('with no source yet')
    elif source == TRANSLATED:
        parts.append('translated from another language')
    elif source:
        parts.append(f'with the earliest copy found at {source}')
    if copy:
        parts.append(f'with another copy at {copy}')
    return ' '.join([noun] + parts) if parts else ''


def index(request):
    """
    Show patch index

    Defines view for https://url.tld/patch/

    :param request:
    :return: HttpResponse
    """
    # Blank words (a space) are no search: they'd otherwise list the whole collection as a search for them
    search_query = request.GET.get('q', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    tag_filter = current_topic_slug(request.GET.get('tag', ''))  # an old slug (before 0079) reads as its new one
    active_source = source_filter(request.GET.get('source', ''))
    active_copy = source_filter(request.GET.get('copy', ''))  # messages listing this source as another copy
    # Newest first, oldest first or best match; with no words, oldest first unless asked, so a list reads in time
    # order as the year, topic and source pages do
    sort = request.GET.get('sort', '')
    if sort not in SORTS:
        sort = 'date' if search_query else 'oldest'
    scope = read_scope(request.GET.get('scope', ''))
    collection = SCOPES[scope]
    patch_messages = []

    all_tags = PatchTag.objects.order_by('name')
    active_tag = tag_filter if tag_filter else ''
    # The scope, for links that change a filter: only when it isn't patch history, so the plain page stays plain
    scope_query = urlencode({'scope': scope}) if scope != DEFAULT_SCOPE else ''
    filter_query = urlencode({k: v for k, v in (('tag', active_tag), ('source', active_source), ('copy', active_copy)) if v})
    scopes = [{'key': key, 'label': label, 'active': key == scope,
               # the same filters, in this scope
               'query': join_queries(filter_query, urlencode({'scope': key}) if key != DEFAULT_SCOPE else '')}
              for key, label in SCOPE_CHOICES]
    # The search form's way to drop the copy filter (its only hidden one), keeping the rest of the search
    clear_filters_query = urlencode([(k, v) for k, v in request.GET.items() if k != 'copy' and v])
    active_tag_name = next((t.name for t in all_tags if t.slug == active_tag), '') if active_tag else ''
    scope_context = {'scope': scope, 'scopes': scopes, 'scope_query': scope_query, 'collection_rule': COLLECTION_RULE,
                     'clear_filters_query': clear_filters_query, 'active_tag_name': active_tag_name}

    # A list by topic or by source, with no search, is the topic's or source's own page at its fixed address
    browsing = not (search_query or start_date or end_date or active_copy) and scope != 'context'
    # Only a topic that exists has a page to go to; any other is said so on the results page
    known_tag = not tag_filter or any(t.slug == tag_filter for t in all_tags)
    if browsing and tag_filter and known_tag and not active_source:
        return redirect('patch:topic', slug=tag_filter, permanent=True)
    if browsing and tag_filter and is_retired(tag_filter) and not active_source:  # a topic retired in 0086
        return redirect('patch:topics', permanent=True)
    if browsing and active_source and not tag_filter and active_source not in (NO_SOURCE, TRANSLATED):
        key = source_page_keys([active_source]).get(active_source)
        if key:
            return redirect('patch:source', key=key, permanent=True)

    form_context = {
        'sort': sort, 'sort_explicit': request.GET.get('sort', '') in SORTS, 'all_tags': all_tags, 'active_tag': active_tag, 'active_source': active_source,
        # The sources credited in this collection, by name, without counts: a count of one collection read as
        # wrong beside the source's page, which lists both
        'active_copy': active_copy,
        'credited_sources': sorted((name for name, _ in credited_source_counts(collection)), key=str.lower),
        'date_range': date_range(), **scope_context,
    }
    if not (search_query or start_date or end_date or any(request.GET.get(name) for name in ('tag', 'source', 'copy'))) \
            and scope == DEFAULT_SCOPE:
        return front_page(request, form_context)

    refined = bool(search_query or start_date or end_date or tag_filter or active_source or active_copy)
    if not refined and scope == 'all':
        # Both collections with nothing to narrow them is the whole archive: the year index lists it, a page at a
        # time, rather than one page of every message
        return render(request, 'patch/index.html', {
            **form_context, 'patch_messages': [], 'whole_archive': True, 'search_query': '', 'is_search': True,
            'noindex': True})

    # A search: words, dates, a topic, a source, a copy or a collection, any of them, as refinements of one list
    found = search_patches(search_query, start_date, end_date, tag_filter, sort, active_source, active_copy,
                           collection)
    # Searching patch history: how many context messages match too, so a search doesn't end at "none found"
    # when the answer is in context
    in_context = 0
    if scope == DEFAULT_SCOPE and refined:
        in_context = len(search_patches(search_query, start_date, end_date, tag_filter, 'date', active_source,
                                        active_copy, CONTEXT).rows)
    start_date, end_date = found.start_date, found.end_date
    # The download holds these results: the same search, of the same collection
    results_query = request.GET.copy()
    results_query.pop('scope', None)
    if tag_filter:
        results_query['tag'] = tag_filter
    if collection:
        results_query['collection'] = scope
    patch_messages = process_search_results(found.rows, found.query)
    return render(request, 'patch/index.html', {
        **form_context,
        'patch_messages': patch_messages,
        'search_query': search_query,
        'results_heading': results_heading(search_query, scope, active_source, active_copy, active_tag_name),
        'unknown_tag': '' if known_tag else tag_filter,
        'in_context': in_context,
        'in_context_query': with_scope(request.GET, 'all') if in_context else '',
        'day_asked': day_asked(search_query),
        'reversed_range': bool(start_date and end_date and isinstance(start_date, datetime)
                               and isinstance(end_date, datetime) and start_date > end_date),
        'start_date': start_date.strftime('%Y-%m-%d') if isinstance(start_date, datetime) else '',
        'end_date': end_date.strftime('%Y-%m-%d') if isinstance(end_date, datetime) else '',
        'is_search': True,
        'results_export_query': results_query.urlencode(),
        'noindex': True,
    })


LATEST_ON_FRONT_PAGE = 20


def front_page(request, form_context: dict):
    """
    /patch/ with no search or filter: the archive's front page. The search form, every year with its counts, the
    latest messages, the topics and sources, and the rest of the archive's pages. Every message is reached through
    the year, topic and source pages at their fixed addresses; this page no longer lists them all.
    """
    latest_ids = list(listed_messages().reverse().values_list('pk', flat=True)[:LATEST_ON_FRONT_PAGE])
    latest = message_rows(PatchMessage.objects.filter(pk__in=latest_ids)
                          .order_by('-patch_date', '-patch_number_this_date'))
    years = listed_years()
    return render(request, 'patch/front.html', {
        **form_context,
        'is_search': False,
        'years': years,
        'total': sum(row['count'] for row in years),
        'history': sum(row['history'] for row in years),
        'context': sum(row['context'] for row in years),
        'latest': latest,
        'browse_tags': listed_tags(),
        'browse_sources': [{**row, 'url': source_link(row['name'], row['key'])} for row in listed_sources()],
        'canonical_url': site_url(reverse('patch:index')),
    })


_RULE_LINE = re.compile(r'^[\s\-=_*~#.]*$')


def message_description(patch_message, section_names, source_name, limit=160) -> str:
    """The page's description for search results: what it is and its date, then its sections (or, with fewer than
    two, the start of its text, as written), then where the text was found. Facts from the message and its record only."""
    day = as_written(patch_message.patch_date)
    what = f'EverQuest {SEARCH_LABELS.get(patch_message.patch_type, "Patch Notes").lower()}'
    text = f'{what} from {day:%B} {day.day}, {day.year}' if day else what
    if len(section_names) >= 2:  # one name ("Hotfix") says less than the text does
        text += ': ' + ', '.join(section_names) + '.'
    else:
        header = ' '.join((patch_message.header or '').split())
        lines = [' '.join(line.split()) for line in (patch_message.body_plaintext or '').splitlines()]
        words = ' '.join(line for line in lines if line and not _RULE_LINE.match(line) and line != header)
        text += (': ' + words) if words else '.'
    if source_name and len(text) + len(source_name) + 24 <= limit:
        text += f' Earliest copy found: {source_name}.'
    if len(text) > limit:
        text = text[:limit - 1].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return text


def view_patch_message(request, slug: str):
    """
    Show patch message

    Defines view for https://url.tld/patch/view/<int:pk>

    :param request:
    :param slug: the slug for the patch message
    :return: HttpResponse
    """
    from quests.models import QuestPatchHistory
    from npcs.models import NPCPatchHistory
    from items.models import ItemPatchHistory
    from spells.models import SpellPatchHistory
    from zones.models import ZonePatchHistory

    patch_message = (PatchMessage.objects.filter(slug=slug)
                     .prefetch_related('sources', 'date_claims', 'line_notes__source', 'references_made__to_message',
                                       'references_received__from_message',
                                       # each source's pinned public file, when one is listed for this visitor
                                       Prefetch('sources__artifacts', queryset=visible_artifacts(request.user)),
                                       Prefetch('imports', queryset=MessageImport.objects.select_related('artifact')
                                                .filter(artifact__in=visible_artifacts(request.user))))
                     .first())
    if patch_message is None:
        return moved_patch(slug, 'patch:view')
    # Previous, next and the year's list are of the message's own collection: patch history, or context
    same_collection = PatchMessage.objects.in_collection(patch_message.collection)
    next_patch = same_collection.filter(
        Q(patch_date=patch_message.patch_date, patch_number_this_date__gt=patch_message.patch_number_this_date) |
        Q(patch_date__gt=patch_message.patch_date)
    ).order_by("patch_date", "patch_number_this_date").first()
    prev_patch = same_collection.filter(
        Q(patch_date=patch_message.patch_date, patch_number_this_date__lt=patch_message.patch_number_this_date) |
        Q(patch_date__lt=patch_message.patch_date)
    ).order_by("-patch_date", "-patch_number_this_date").first()
    comments = Comment.objects.filter(patch_message=patch_message).filter(active=True)

    patches_this_year = same_collection.filter(patch_year=patch_message.patch_year)
    # Patch dates are stored as written, so group them by month in UTC rather than the site's time zone.
    # Within a month, in date order (and by number on the same day), not in the order they were added
    patches_by_month = (patches_this_year.annotate(month=TruncMonth('patch_date', tzinfo=dt_timezone.utc))
                        .order_by("month", "patch_date", "patch_number_this_date"))
    patches_by_month_dict = {}
    for patch in patches_by_month:
        month_key = patch.month.strftime('%B')  # For example, 'January 2025'
        if month_key not in patches_by_month_dict:
            patches_by_month_dict[month_key] = []
        patches_by_month_dict[month_key].append(patch)

    quest_history = (
        QuestPatchHistory.objects
        .filter(patch=patch_message)
        .select_related('quest')
        .order_by('quest__name')
    )
    npc_history = (
        NPCPatchHistory.objects
        .filter(patch=patch_message)
        .order_by('npc_name')
    )
    item_history = (
        ItemPatchHistory.objects
        .filter(patch=patch_message)
        .order_by('item_name')
    )
    spell_history = (
        SpellPatchHistory.objects
        .filter(patch=patch_message)
        .order_by('spell_name')
    )
    zone_history = (
        ZonePatchHistory.objects
        .filter(patch=patch_message)
        .order_by('zone_long_name')
    )

    new_comment = None  # Comment posted
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, "You must be logged in to post a comment.")
            comment_form = CommentForm()
        else:
            comment_form = CommentForm(data=request.POST)
            if comment_form.is_valid():
                new_comment = comment_form.save(commit=False)
                new_comment.patch_message = patch_message
                new_comment.username = request.user
                new_comment.save()
                messages.success(request, "Success! Your comment is awaiting moderation.")
            else:
                messages.error(request, "Your comment did not submit successfully.")
    else:
        comment_form = CommentForm()

    # The source credited's page, or the search filter for it if it has none
    credited = patch_message.credited_source
    credited_source_url = (source_link(credited.name, source_page_keys([credited.name]).get(credited.name))
                           if credited else None)

    # The message's sections, listed above its text: each top section's line (after the archive's header block,
    # when there is one), and its heading lines marked in the text
    found, styled = heading_lines(patch_message.body_plaintext)
    offset = 4 if patch_message.header else 0  # text_as_written: a rule, the header, a rule, a blank line
    top = min((level for _, _, level in found), default=0)
    sections = [{'line': index + 1 + offset, 'name': name} for index, name, level in found if level == top]
    credited = patch_message.credited_source
    description = message_description(patch_message, [section['name'] for section in sections],
                                      credited.name if credited else '')
    line_marks = SimpleNamespace(notes=None, headings={index + 1 + offset for index in styled})

    line_notes = list(patch_message.line_notes.all())
    for note in line_notes:
        note.patch_message = patch_message  # its message's notes, without another query
    line_marks.notes = line_notes

    return render(request=request,
                  context={
                      "patch_message": patch_message,
                      "next_patch": next_patch,
                      "prev_patch": prev_patch,
                      "patches_by_month": patches_by_month_dict,
                      "current_month": patch_message.patch_date.strftime('%B'),
                      "sections": sections,
                      "meta_description": description,  # for search results
                      "comments": comments,
                      "new_comment": new_comment,
                      "comment_form": comment_form,
                      "quest_history": quest_history,
                      "npc_history": npc_history,
                      "item_history": item_history,
                      "spell_history": spell_history,
                      "zone_history": zone_history,
                      "citation": citations(patch_message),
                      # Notes about particular lines: marked on the lines, linked from the notes, and named in
                      # the citation box when the lines selected include them
                      "line_notes": line_notes,
                      "line_marks": line_marks,  # the notes, and the lines that head sections
                      # The messages this one refers to, and those that refer to it, with the words as evidence
                      "references_made": list(patch_message.references_made.all()),
                      "references_received": list(patch_message.references_received.all()),
                      # Each note with the copy it's about (none for the message's own note), so the
                      # citation box can say whose note it is and list a note pinned to several ranges once
                      "line_notes_data": [{'first': n.first_line, 'last': n.last_line, 'lines': n.lines_label,
                                           'id': n.note_id, 'copy': n.source.name if n.source_id else '',
                                           'text': n.note_text} for n in line_notes],
                      "collection_rule": COLLECTION_RULE,
                      "page_url": page_url(patch_message),
                      # The text's published checksum: the rule it follows, and the address of the bytes hashed
                      "checksum_rule": CANONICAL_RULE,
                      "text_url": site_url(patch_message.text_url),
                      "breadcrumbs": breadcrumbs(
                          ('Patch Archive', reverse('patch:index')), ('All years', reverse('patch:years')),
                          (str(patch_message.patch_year), reverse('patch:year', kwargs={'year': patch_message.patch_year})),
                          (' '.join(patch_message.title.split()), patch_message.get_absolute_url()))
                      if patch_message.patch_year else '',
                      "credited_source_url": credited_source_url,
                      # This message's date on its year's page
                      "timeline_url": (reverse('patch:year', kwargs={'year': patch_message.patch_year}) + '#'
                                       + date_anchor(patch_day(patch_message.patch_date))),
                  },
                  template_name="patch/view_patch_message.html")


def view_with_slash(request, slug: str):
    """/patch/view/<slug>/: a permanent redirect to the message's address, which has no slash, with the query."""
    if not PatchMessage.objects.filter(slug=slug).exists():
        # No message here: the old address's own redirect (or a 404), never a permanent redirect to nothing
        earlier = PatchSlugRedirect.objects.select_related('patch_message').filter(old_slug=slug).first()
        if earlier is None:
            raise Http404('No patch message has this address.')
        slug = earlier.patch_message.slug
    location = reverse('patch:view', kwargs={'slug': slug})
    query = request.META.get('QUERY_STRING', '')
    return HttpResponsePermanentRedirect(f'{location}?{query}' if query else location)


def patch_raw(request, slug: str):
    """
    The message as written (header box and text) as plain text, shown in the browser (the message page's
    Download button saves it as <slug>.txt). A Link header names the message's page as the canonical address,
    so a search engine or archive reading this text knows the page it belongs to.
    """
    patch_message = PatchMessage.objects.filter(slug=slug).first()
    if patch_message is None:
        return moved_patch(slug, 'patch:raw')
    response = HttpResponse(
        patch_message.text_as_written,
        content_type='text/plain; charset=utf-8',
    )
    response['Content-Disposition'] = f'inline; filename="{slug}.txt"'
    response['Link'] = f'<{page_url(patch_message)}>; rel="canonical"'
    return response


def patch_text(request, slug: str):
    """
    The message's text in the canonical form its published checksum is taken over (patch/text_hash.py): the
    header, a line feed, then the text, as UTF-8. These are exactly the bytes hashed, so
    `curl -sfS <this address> | sha256sum` prints the checksum on the message's page. The stored text is not
    changed to make it. The message's page is named as the canonical address, as for the raw text.
    """
    patch_message = PatchMessage.objects.filter(slug=slug).first()
    if patch_message is None:
        return moved_patch(slug, 'patch:text')
    response = HttpResponse(patch_message.canonical_text.encode('utf-8'), content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = f'inline; filename="{slug}.txt"'
    response['Link'] = f'<{page_url(patch_message)}>; rel="canonical"'
    response['X-Robots-Tag'] = 'noindex'  # the page is what's indexed; this is its text for checking
    return response


FILTER_PARAMS = ('q', 'start_date', 'end_date', 'tag', 'source', 'copy', 'sort')
# The parameters that make /patch/ a search or filtered list rather than the archive's front page: those pages
# are not indexed (the links on them are followed), and only the plain /patch/ names itself as canonical
def is_index_variant(request) -> bool:
    """Whether this request for /patch/ has a search, filter, sort or page parameter, even an empty one."""
    return any(param in request.GET for param in INDEX_VARIANT_PARAMS)


def exported_messages(request):
    """
    The patch messages an export holds, with the start of its file name.

    With no search, dates or tag in the address, that is the whole archive, oldest first. Otherwise it is
    what the patch notes page lists for the same address: oldest first, or best match first when sorted
    that way. Either way it holds both collections, unless collection=history or collection=context asks for
    one, and then its file name says which (everquest-patch-history-..., everquest-context-...).
    """
    get = request.GET
    collection = export_collection(get.get('collection', ''))
    base = EXPORT_NAMES[collection]
    patches = (PatchMessage.objects.in_collection(collection).select_related('variant_of')
               .prefetch_related('tags', 'date_claims', 'sources'))
    if not any(get.get(p, '').strip() for p in FILTER_PARAMS if p != 'sort'):
        return patches.order_by('patch_date', 'patch_number_this_date'), base
    found = search_patches(get.get('q', ''), get.get('start_date', ''), get.get('end_date', ''),
                           current_topic_slug(get.get('tag', '')), get.get('sort', 'date'), source_filter(get.get('source', '')),
                           source_filter(get.get('copy', '')), collection)
    ids = [row['id'] for row in found.rows]
    if get.get('sort') == 'relevance' and found.query.fulltext_query:
        by_id = patches.in_bulk(ids)
        messages_ = [by_id[i] for i in ids if i in by_id]
    else:
        messages_ = list(patches.filter(id__in=ids).order_by('patch_date', 'patch_number_this_date'))
    name = '-'.join(part for part in (base, slugify(get.get('q', ''))[:40],
                                      slugify(current_topic_slug(get.get('tag', ''))),
                                      source_file_part(source_filter(get.get('source', ''))),
                                      copy_file_part(source_filter(get.get('copy', '')))) if part)
    return messages_, name


def copy_file_part(copy: str) -> str:
    """The part of an export's file name that names its copy filter."""
    return f'copy-{slugify(copy)[:40]}' if slugify(copy) else ''


def source_file_part(source: str) -> str:
    """The part of an export's file name that names its source filter."""
    return {NO_SOURCE: 'no-source', TRANSLATED: 'translated'}.get(source, slugify(source)[:40])


def export_filename(name: str, patches, extension: str) -> str:
    """<name>-<first year>-<last year>.<extension>, from the years of the messages exported."""
    if isinstance(patches, list):
        years = [pm.patch_year for pm in patches if pm.patch_year]
        span = {'first': min(years, default=None), 'last': max(years, default=None)}
    else:
        span = patches.aggregate(first=Min('patch_year'), last=Max('patch_year'))
    if span['first'] is None:
        return f'{name}.{extension}'
    if span['first'] == span['last']:
        return f"{name}-{span['first']}.{extension}"
    return f"{name}-{span['first']}-{span['last']}.{extension}"


def export_json(request):
    """Stream the archive, or the messages a search found, as a JSON array."""
    patches, name = exported_messages(request)

    def rows():
        yield '[\n'
        for i, pm in enumerate(patches):
            record = {
                'title': pm.title,
                'header': pm.header,
                'slug': pm.slug,
                'patch_date': written_iso(pm.patch_date) or None,
                'patch_year': pm.patch_year,
                'patch_type': pm.patch_type,
                'expansion': pm.expansion,
                'tags': [t.slug for t in pm.tags.all()],
                'body_plaintext': pm.body_plaintext or '',
                'source_notes': pm.source_notes or '',
                'source_name': pm.credited_source.name if pm.credited_source else '',
                'source_url': pm.credited_source.url if pm.credited_source else '',
                'translated_from': pm.translated_from,
                'other_sources': [{'name': s.name, 'url': s.url, 'translated_from': s.translated_from,
                                   'posted': s.posted, 'note': s.note} for s in pm.other_sources],
                'date_basis': pm.date_basis,
                'other_dates': [{'date': c.claimed_date.isoformat(), 'source_name': c.source_name,
                                 'source_url': c.source_url, 'note': c.note} for c in pm.date_claims.all()],
                'variant_of': pm.variant_of.slug if pm.variant_of else None,
                'url': request.build_absolute_uri(pm.get_absolute_url()),
                'collection': pm.collection,
                # The published checksum of the text (patch/text_hash.py), and the address of the bytes it's of
                'text_sha256': pm.text_sha256,
                'text_url': site_url(pm.text_url),
            }
            if i > 0:
                yield ',\n'
            yield json.dumps(record, ensure_ascii=False)
        yield '\n]'

    response = StreamingHttpResponse(rows(), content_type='application/json; charset=utf-8')
    filename = export_filename(name, patches, 'json')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


class _Echo:
    """Minimal file-like object for csv.writer in a streaming response."""
    def write(self, value):
        return value


def export_csv(request):
    """Stream the archive, or the messages a search found, as a CSV file."""
    writer = csv.writer(_Echo())
    patches, name = exported_messages(request)

    def rows():
        yield writer.writerow([
            'title', 'header', 'slug', 'patch_date', 'patch_year',
            'patch_type', 'expansion', 'tags', 'body_plaintext', 'source_notes',
            'source_name', 'source_url', 'translated_from', 'other_sources', 'date_basis', 'other_dates',
            'variant_of', 'url', 'collection',  # new columns go at the end, so older readers still work
            'text_sha256', 'text_url',
        ])
        for pm in patches:
            yield writer.writerow([
                pm.title,
                pm.header,
                pm.slug,
                written_iso(pm.patch_date),
                pm.patch_year,
                pm.patch_type,
                pm.expansion or '',
                '|'.join(t.slug for t in pm.tags.all()),
                pm.body_plaintext or '',
                pm.source_notes or '',
                pm.credited_source.name if pm.credited_source else '',
                pm.credited_source.url if pm.credited_source else '',
                pm.translated_from,
                '|'.join(f'{s.name} {s.url}'.strip() for s in pm.other_sources),
                pm.date_basis,
                '|'.join(f'{c.claimed_date.isoformat()} {c.source_name}' for c in pm.date_claims.all()),
                pm.variant_of.slug if pm.variant_of else '',
                request.build_absolute_uri(pm.get_absolute_url()),
                pm.collection,
                pm.text_sha256,
                site_url(pm.text_url),
            ])

    response = StreamingHttpResponse(
        (row for row in rows()),
        content_type='text/csv; charset=utf-8',
    )
    filename = export_filename(name, patches, 'csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
