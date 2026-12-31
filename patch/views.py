import csv
import json
from collections import OrderedDict
from django.http import HttpResponse, HttpResponsePermanentRedirect, StreamingHttpResponse
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.db import connection
from django.db.models import Q
from django.utils.html import escape
from django.utils.text import slugify
from urllib.parse import urlencode
from django.utils.safestring import mark_safe
import re
from itertools import groupby
from django.db.models import Count, Max, Min
from django.contrib import messages
from django.db.models.functions import TruncMonth

from .templatetags.patch_dates import written_iso
from .models import (COLLECTION_RULE, CONTEXT, DATE_BASIS_CHOICES, PATCH_HISTORY, KnownMissingMessage, PatchMessage,
                     PatchSlugRedirect, PatchSource, PatchTag, SourceProfile, EXPANSION_CHOICES, collection_of,
                     credited_source_field)
from .models import Comment
from datetime import datetime, timedelta, timezone as dt_timezone
from .forms import CommentForm
from .citation import citations, page_url, site_url
from .listing import (date_anchor, listed_messages, listed_sources, listed_tags, listed_years, message_rows,
                      source_link, source_page_keys)
from .search import NO_SOURCE, TRANSLATED, search_patches, source_filter
from .tagging import PATCH_TAGS, tag_keywords
from .utils import patch_day

EXPANSION_ORDER = [exp for exp, _ in EXPANSION_CHOICES]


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
    """Search results with their title and an excerpt highlighted."""
    patterns = query.highlight_patterns()
    highlighter = re.compile('|'.join(f'(?:{p})' for p in patterns), re.IGNORECASE) if patterns else None
    processed = []
    for result in results:
        row = dict(result)
        row['title_highlighted'] = highlight_text(result['title'], highlighter)
        if result['body_plaintext']:
            row['content_preview'] = highlight_text(excerpt(result['body_plaintext'], highlighter), highlighter)
        processed.append(row)
    return processed


def topics(request):
    """The topics page: how topic tags are assigned, and the words each looks for."""
    keywords = tag_keywords()
    counts = dict(PatchTag.objects.annotate(n=Count('patches')).values_list('slug', 'n'))
    return render(request, 'patch/topics.html', {
        # has_page: whether the topic's tag exists, so its page at /patch/tag/<slug>/ does
        'topics': [{'slug': slug, 'name': name, 'keywords': keywords.get(slug, []), 'count': counts.get(slug, 0),
                    'has_page': slug in counts}
                   for slug, name in PATCH_TAGS],
        'total': PatchMessage.objects.count(),
    })


# The patch notes page's scope parameter: which collection it lists and searches. Patch history unless asked.
SCOPES = {'history': PATCH_HISTORY, 'context': CONTEXT, 'all': None}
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


# Create your views here.
def index(request):
    """
    Show patch index

    Defines view for https://url.tld/patch/

    :param request:
    :return: HttpResponse
    """
    search_query = request.GET.get('q', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    tag_filter = request.GET.get('tag', '')
    active_source = source_filter(request.GET.get('source', ''))
    active_copy = source_filter(request.GET.get('copy', ''))  # messages listing this source as another copy
    sort = 'relevance' if request.GET.get('sort') == 'relevance' else 'date'
    scope = read_scope(request.GET.get('scope', ''))
    collection = SCOPES[scope]
    patch_messages = []

    all_tags = PatchTag.objects.order_by('name')
    active_tag = tag_filter if tag_filter else ''
    # The scope, for links that change a filter: only when it isn't patch history, so the plain page stays plain
    scope_query = urlencode({'scope': scope}) if scope != DEFAULT_SCOPE else ''
    filter_query = urlencode({k: v for k, v in (('tag', active_tag), ('source', active_source), ('copy', active_copy)) if v})
    # The source filters and the scope, for links that change only the topic
    source_query = join_queries(urlencode({k: v for k, v in (('source', active_source), ('copy', active_copy)) if v}),
                                scope_query)
    scopes = [{'key': key, 'label': label, 'active': key == scope,
               # the same filters, in this scope
               'query': join_queries(filter_query, urlencode({'scope': key}) if key != DEFAULT_SCOPE else '')}
              for key, label in SCOPE_CHOICES]
    # The search form's way to drop the topic and source filters, keeping the search itself
    clear_filters_query = urlencode([(k, v) for k, v in request.GET.items() if k not in ('tag', 'source', 'copy') and v])
    active_tag_name = next((t.name for t in all_tags if t.slug == active_tag), '') if active_tag else ''
    scope_context = {'scope': scope, 'scopes': scopes, 'scope_query': scope_query, 'collection_rule': COLLECTION_RULE,
                     'clear_filters_query': clear_filters_query, 'active_tag_name': active_tag_name}

    if search_query or start_date or end_date:
        found = search_patches(search_query, start_date, end_date, tag_filter, sort, active_source, active_copy,
                               collection)
        start_date, end_date = found.start_date, found.end_date
        # The download holds these results: the same search, of the same collection
        results_query = request.GET.copy()
        results_query.pop('scope', None)
        if collection:
            results_query['collection'] = scope
        patch_messages = process_search_results(found.rows, found.query) if found.query else found.rows
        return render(request, 'patch/index.html', {
            'patch_messages': patch_messages,
            'search_query': search_query,
            'start_date': start_date.strftime('%Y-%m-%d') if isinstance(start_date, datetime) else '',
            'end_date': end_date.strftime('%Y-%m-%d') if isinstance(end_date, datetime) else '',
            'is_search': True,
            'sort': sort,
            'all_tags': all_tags,
            'active_tag': active_tag,
            'active_source': active_source,
            'active_copy': active_copy,
            'credited_sources': credited_source_counts(collection),
            'filter_query': filter_query,
            'source_query': source_query,
            'results_export_query': results_query.urlencode(),
            'date_range': date_range(),
            'noindex': True,
            **scope_context,
        })
    elif not is_index_variant(request):
        return front_page(request, {
            'is_search': False, 'sort': sort, 'all_tags': all_tags, 'active_tag': '', 'active_source': '',
            'active_copy': '', 'date_range': date_range(), **scope_context,
        })
    else:
        # Get patches grouped by year
        patches_qs = (
            PatchMessage.objects.in_collection(collection)
            .order_by('-patch_year', '-patch_date', '-patch_number_this_date')
        )
        if tag_filter:
            patches_qs = patches_qs.filter(tags__slug=tag_filter)
        if active_source == NO_SOURCE:
            patches_qs = patches_qs.filter(sources__isnull=True)
        elif active_source == TRANSLATED:
            patches_qs = (patches_qs.annotate(credited_language=credited_source_field('translated_from'))
                          .exclude(credited_language__isnull=True).exclude(credited_language=''))
        elif active_source:
            patches_qs = patches_qs.annotate(credited=credited_source_field('name')).filter(credited=active_source)
        if active_copy:
            patches_qs = patches_qs.filter(id__in=PatchSource.objects.filter(position__gt=0, name=active_copy)
                                           .values('patch_message_id'))

        patches_by_year = patches_qs.values('patch_year', 'title', 'slug', 'patch_date', 'body_plaintext', 'patch_type')

        # Group patches by year and count patches per year
        years_data = (
            patches_qs
            .values('patch_year')
            .annotate(count=Count('id'))
            .order_by('-patch_year')
        )

        # Expansion-grouped data
        patches_for_expansion = (
            patches_qs
            .order_by('patch_date', 'patch_number_this_date')
            .values('expansion', 'title', 'slug', 'patch_date', 'patch_type')
        )

        expansion_display = dict(EXPANSION_CHOICES)
        patches_by_expansion_raw = OrderedDict()
        for patch in patches_for_expansion:
            exp = patch['expansion'] or 'unknown'
            if exp not in patches_by_expansion_raw:
                patches_by_expansion_raw[exp] = []
            patches_by_expansion_raw[exp].append(patch)

        patches_by_expansion = [
            {
                'key': exp,
                'display': expansion_display.get(exp, exp),
                'patches': patches_by_expansion_raw[exp],
                'count': len(patches_by_expansion_raw[exp]),
            }
            for exp in EXPANSION_ORDER
            if exp in patches_by_expansion_raw
        ]

        # The downloads hold what the page lists: these messages, of the scope's collection (patch history by
        # default, as the page lists), both collections only when the page shows both
        export_query = join_queries(filter_query, urlencode({'collection': scope}) if collection else '')

        # Return browse template
        variant = is_index_variant(request)
        return render(request, 'patch/index.html', {
            'patches_by_year': patches_by_year,
            'years_data': years_data,
            'patches_by_expansion': patches_by_expansion,
            # The listing pages at fixed addresses, so a crawler starting here reaches every message
            'browse_years': listed_years(),
            'browse_tags': listed_tags(),
            'browse_sources': [{**row, 'url': source_link(row['name'], row['key'])} for row in listed_sources()],
            'is_search': False,
            'sort': sort,
            'all_tags': all_tags,
            'active_tag': active_tag,
            'active_source': active_source,
            'active_copy': active_copy,
            'credited_sources': credited_source_counts(collection),
            'filter_query': filter_query,
            'source_query': source_query,
            'export_query': export_query,
            'date_range': date_range(),
            # A filtered list isn't indexed; the plain /patch/ (even with other parameters) is the canonical one
            'noindex': variant,
            'canonical_url': None if variant else site_url(reverse('patch:index')),
            **scope_context,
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
        'years': years,
        'total': sum(row['count'] for row in years),
        'history': sum(row['history'] for row in years),
        'context': sum(row['context'] for row in years),
        'latest': latest,
        'browse_tags': listed_tags(),
        'browse_sources': [{**row, 'url': source_link(row['name'], row['key'])} for row in listed_sources()],
        'canonical_url': site_url(reverse('patch:index')),
    })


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

    patch_message = PatchMessage.objects.filter(slug=slug).prefetch_related('sources', 'date_claims').first()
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

    return render(request=request,
                  context={
                      "patch_message": patch_message,
                      "next_patch": next_patch,
                      "prev_patch": prev_patch,
                      "patches_by_month": patches_by_month_dict,
                      "current_month": patch_message.patch_date.strftime('%B'),
                      "default_tab": "markdown" if patch_message.markdown_edited else "plaintext",
                      "comments": comments,
                      "new_comment": new_comment,
                      "comment_form": comment_form,
                      "quest_history": quest_history,
                      "npc_history": npc_history,
                      "item_history": item_history,
                      "spell_history": spell_history,
                      "zone_history": zone_history,
                      "citation": citations(patch_message),
                      "collection_rule": COLLECTION_RULE,
                      "page_url": page_url(patch_message),
                      "credited_source_url": credited_source_url,
                      # This message's date on its year's page
                      "timeline_url": (reverse('patch:year', kwargs={'year': patch_message.patch_year}) + '#'
                                       + date_anchor(patch_day(patch_message.patch_date))),
                  },
                  template_name="patch/view_patch_message.html")


def view_with_slash(request, slug: str):
    """/patch/view/<slug>/: a permanent redirect to the message's address, which has no slash, with the query."""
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


FILTER_PARAMS = ('q', 'start_date', 'end_date', 'tag', 'source', 'copy', 'sort')
# The parameters that make /patch/ a search or filtered list rather than the archive's front page: those pages
# are not indexed (the links on them are followed), and only the plain /patch/ names itself as canonical
INDEX_VARIANT_PARAMS = FILTER_PARAMS + ('page', 'scope')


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
                           get.get('tag', ''), get.get('sort', 'date'), source_filter(get.get('source', '')),
                           source_filter(get.get('copy', '')), collection)
    ids = [row['id'] for row in found.rows]
    if get.get('sort') == 'relevance' and found.query.fulltext_query:
        by_id = patches.in_bulk(ids)
        messages_ = [by_id[i] for i in ids if i in by_id]
    else:
        messages_ = list(patches.filter(id__in=ids).order_by('patch_date', 'patch_number_this_date'))
    name = '-'.join(part for part in (base, slugify(get.get('q', ''))[:40],
                                      slugify(get.get('tag', '')),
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
                'body_markdown': pm.body_markdown or '',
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
            ])

    response = StreamingHttpResponse(
        (row for row in rows()),
        content_type='text/csv; charset=utf-8',
    )
    filename = export_filename(name, patches, 'csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
