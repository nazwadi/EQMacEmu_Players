import csv
import datetime
import hashlib
from pathlib import Path
from collections import OrderedDict

from django.conf import settings
from django.core.cache import cache
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connections
from django.db.models import F, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_safe


def _templates_version():
    """
    A short digest of the zone page's templates: part of the key its rendered game-data tabs are cached under, so a
    deploy that changes how they look is seen at once instead of when the cached copies expire.
    """
    folder = Path(__file__).resolve().parent / 'templates' / 'zones'
    digest = hashlib.sha256()
    for path in sorted([folder / 'view_zone.html', *(folder / 'includes').glob('*.html')]):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


TEMPLATES_VERSION = _templates_version()

from common.expansion import ERA_SHORT_NAMES
from common.models.npcs import NPCTypes
from common.models.zones import Zone
from npcs.templatetags.npc_filters import clean_name
from quests.models import Quests
from zones import exports, zem
from patch.utils import patch_day
from zones.models import (GUIDE_PLACEMENTS, ZONE_CHANGE_EXPANSIONS, GameDataRelease, ZoneExperienceModifier,
                          ZoneGuide, ZonePatchHistory)
from zones.reference import (ALL_ON, BIND_RULES, CACHE_SECONDS, GAME_DB, HELPER_RACES, era_name, game_tables_stamp,
                             get_zone_reference, loc_figure, map_outline, parse_loc, without_helpers)

SHORT_NAMES_KEY = 'zones:short-names'


@require_safe
def index(request):
    """
    Displays the /zones/ page

    :param request: Http request
    :return: Http response
    """
    return render(request=request, template_name="zones/index.html")


@require_safe
def maps(request):
    """/zones/maps: the zone connection maps of Classic, Kunark and Velious (once a tab of the zone index)."""
    return render(request=request, template_name="zones/maps.html")


def canonical_short_name(short_name):
    """
    The zone table's own spelling of a short name ('Sebilis' -> 'sebilis'), or None for no such zone. The zone table
    compares short names without case, so each spelling would otherwise be a page of its own.
    """
    key = f'{SHORT_NAMES_KEY}:{game_tables_stamp()}'
    names = cache.get(key)
    if names is None:
        with connections[GAME_DB].cursor() as cursor:
            cursor.execute('SELECT short_name FROM zone')
            names = {row[0].lower(): row[0] for row in cursor.fetchall() if row[0]}
        cache.set(key, names, CACHE_SECONDS)
    return names.get(short_name.lower())


def _zone_or_redirect(request, short_name, url_name, **kwargs):
    """(data, None) for the zone, or (None, a 301 to its canonical address) when spelled otherwise; 404 if none."""
    canonical = canonical_short_name(short_name)
    if canonical is None:
        raise Http404(f'No zone has the short name {short_name!r}.')
    if canonical != short_name:
        url = reverse(url_name, kwargs=dict(kwargs, short_name=canonical))
        query = request.META.get('QUERY_STRING')
        return None, redirect(f'{url}?{query}' if query else url, permanent=True)
    data = get_zone_reference(canonical)
    if data is None:
        raise Http404(f'No zone has the short name {short_name!r}.')
    return data, None


def page_url(short_name):
    """The zone page's permanent address, on the site's canonical host (settings.SITE_URL)."""
    return f"{settings.SITE_URL.rstrip('/')}{reverse('zones:view', args=[short_name])}"


def zone_quests_for(request, short_name, npc_names, drafts=None):
    """
    Quests the site documents for the zone: those starting in it and those it is a related zone of. Staff also see
    drafts (unless drafts is False). Each quest gets starting_npc_name, from npc_names (the zone's NPCs) or the game
    database; reward_items, its item rewards (ItemReward) in their reward groups' order; and used_items, the other
    items the quest involves (quest_items: hand-ins, components), by name, leaving out those it also gives as rewards.
    """
    quests = (Quests.objects.filter(Q(starting_zone=short_name) | Q(related_zones__short_name=short_name))
              .distinct().prefetch_related('related_npcs', 'itemreward_rewards', 'quest_items').order_by('minimum_level', 'name'))
    if not (request.user.is_staff if drafts is None else drafts):
        quests = quests.filter(status='published')
    quests = list(quests)
    names = dict(npc_names)
    missing = {q.starting_npc_id for q in quests if q.starting_npc_id and q.starting_npc_id not in names}
    if missing:
        names.update(NPCTypes.objects.filter(id__in=missing).values_list('id', 'name'))
    for quest in quests:
        quest.starting_npc_name = names.get(quest.starting_npc_id)
        quest.reward_items = sorted(quest.itemreward_rewards.all(), key=lambda r: (r.reward_group, r.id))
        rewarded = {r.item_id for r in quest.reward_items}
        quest.used_items = sorted((i for i in quest.quest_items.all() if i.item_id not in rewarded),
                                  key=lambda i: (i.name.lower(), i.item_id))
    return quests


def map_marks(request, data):
    """
    What the address asks the map to mark: ?loc=y,x[,z] (one point) or ?npc=<id> (the NPC's spawn points). None
    when it asks for nothing, or for something that isn't there. A /loc comes with the small map of it the page
    draws without JavaScript (figure: the zone's outline and the point), when the zone has map files.
    """
    loc = parse_loc(request.GET.get('loc'))
    if loc:
        outline = map_outline(data['short_name'])
        text = ", ".join(str(c) for c in loc if c is not None)
        return {'kind': 'loc', 'label': f'/loc {text}', 'text': text,
                'points': [{'y': loc[0], 'x': loc[1], 'z': loc[2]}], 'fit': False,
                'outline': outline['d'] if outline else None,
                'figure': loc_figure(outline, loc) if outline else None}
    npc_id = request.GET.get('npc', '')
    if npc_id.isdigit():
        npc = next((n for n in data['npcs'] if n['id'] == int(npc_id)), None)
        if npc:
            points = [{'y': p['loc'][0], 'x': p['loc'][1], 'z': p['loc'][2], 'id': p['id']}
                      for p in data['spawn_points'] if npc['id'] in p['npc_ids']]
            name = clean_name(npc['name'])
            return {'kind': 'npc', 'npc_id': npc['id'], 'name': name, 'points': points, 'fit': True,
                    'label': f'the {len(points)} spawn point{"s" if len(points) != 1 else ""} of {name}'}
    return None


# The zone's rules as short flags, from its zone table row, as TAKP's server reads them (zone/zone.cpp
# Zone::LoadZoneCFG, zone/spell_effects.cpp bind, zone/spells.cpp outdoor-only spells, zone/zoning.cpp entry)
BIND_FLAGS = {0: 'No binding', 1: 'Casters can Bind', 2: 'Anyone can Bind', 3: 'Casters can Bind (others in bind areas)'}


def zone_rules(zone):
    """[(flag, longer text for its title)]: binding, outdoor, levitation, combat and who may enter."""
    rules = [(BIND_FLAGS.get(zone['canbind'], f'Bind rule {zone["canbind"]}'), BIND_RULES.get(zone['canbind'], ''))]
    rules.append(('Outdoor', 'Outdoor-only spells and mounts work here') if zone['castoutdoor']
                 else ('Indoor', 'Outdoor-only spells and mounts do not work here'))
    rules.append(('Levitate', 'Levitation works here') if zone['canlevitate']
                 else ('No levitation', 'Levitation does not work here'))
    if not zone['cancombat']:
        rules.append(('No combat', 'Combat is not allowed here'))
    if zone['hotzone']:
        rules.append(('Hot zone', 'Set as a hot zone, with extra experience'))
    if zone['min_level']:
        rules.append((f'Level {zone["min_level"]}+ to enter', ''))
    if zone['flag_needed']:
        rules.append(('Zone flag needed', f'A flag is needed to enter ({zone["flag_needed"]})'))
    if zone['min_status']:
        rules.append(('Staff only', f'Account status {zone["min_status"]} needed to enter'))
    return rules


def zone_zem(zone):
    """
    The ZEM the zone page shows: the value when the zone opens (TAKP's, in the zone's own era), and whether it
    changes in a later era; the ZEM page (/zones/zem) has every era's value and its source.
    """
    takp = zem.takp_zem(zone)
    opening = next((e['value'] for e in takp['eras'] if e['open']), takp['table'])
    return {'value': opening, 'varies': takp['differs']}


# A guide section's own heading, when it only says what the standard heading above it says, isn't repeated under it
# (its stored text stays as it is)
SAME_AS_PLACEMENT = {
    'map': {'map'},
    'camps': {'camps'},
    'dangers': {'dangers'},
    'benefits': {'benefits'},
    'travel': {'travel to and from', 'traveling to and from', 'travelling to and from'},
    'lore': {'history and lore', 'history', 'lore'},
    'changes': {'how this zone changed'},
}


def guide_placed(sections):
    """{placement: [section]} in page order; each section gets show_heading."""
    placed = {placement: [] for placement, _ in GUIDE_PLACEMENTS}
    for section in sections:
        section.show_heading = bool(section.heading) and \
            section.heading.strip().lower() not in SAME_AS_PLACEMENT.get(section.placement, ())
        placed.setdefault(section.placement, []).append(section)
    return placed


# Each expansion's release day, to place a change known only by its expansion among dated ones (the patch
# archive's dates, patch/management/commands/import_patches.py)
EXPANSION_STARTS = {0: datetime.date(1999, 3, 16), 1: datetime.date(2000, 4, 24), 2: datetime.date(2000, 12, 5),
                    3: datetime.date(2001, 12, 4), 4: datetime.date(2002, 10, 22)}
EXPANSION_LABELS = dict(ZONE_CHANGE_EXPANSIONS)


def citation_entry(citation):
    """A citation as the page and the JSON show it: its text and where it leads."""
    if citation.patch_id:
        patch = citation.patch
        return {'patch_slug': patch.slug, 'url': patch.get_absolute_url(),
                'text': f'{patch_day(patch.patch_date):%b} {patch_day(patch.patch_date).day}, '
                        f'{patch_day(patch.patch_date).year}: {patch.title}'}
    return {'patch_slug': None, 'url': citation.url or '', 'text': citation.text}


def number_citations(entries):
    """Number the citations of a list of entries in reading order ([1], [2]...), in place."""
    n = 0
    for entry in entries:
        for citation in entry['citations']:
            n += 1
            citation['n'] = n
    return entries


def zone_changes(guide, zone_patch_history):
    """
    "How this zone changed", oldest first: the editors' change entries (ZoneChange) with their citations, and the
    patch messages linked to the zone (ZonePatchHistory), each an entry dated by its message and cited to it, unless
    an editor's entry already cites that message. A change known only by its expansion sits at the expansion's start.
    Citations are numbered through the list.
    """
    entries = []
    cited = set()
    for change in (guide.changes.all() if guide else ()):
        citations = [citation_entry(c) for c in change.citations.all()]
        cited.update(c.patch_id for c in change.citations.all() if c.patch_id)
        entries.append({'id': f'change-{change.id}', 'kind': 'editor', 'date': change.when_date,
                        'expansion': change.when_expansion,
                        'expansion_name': EXPANSION_LABELS.get(change.when_expansion, ''),
                        'summary': change.summary, 'note': '', 'citations': citations, 'order': change.order})
    for history in zone_patch_history:
        if history.patch_id in cited:
            continue
        cited.add(history.patch_id)
        patch = history.patch
        entries.append({'id': f'change-patch-{history.id}', 'kind': 'patch history', 'date': patch_day(patch.patch_date),
                        'expansion': None, 'expansion_name': '', 'summary': patch.title,
                        'note': history.notes, 'role': history.get_role_display(),
                        'citations': [{'patch_slug': patch.slug, 'url': patch.get_absolute_url(),
                                       'text': f'{patch_day(patch.patch_date):%b} {patch_day(patch.patch_date).day}, '
                                               f'{patch_day(patch.patch_date).year}: {patch.title}'}],
                        'order': 0})
    entries.sort(key=lambda e: (e['date'] or EXPANSION_STARTS.get(e['expansion'], datetime.date.max),
                                e['date'] is None, e['order']))
    return number_citations(entries)


def section_citations(placed):
    """Each guide section gets citations: its ZoneCitation rows, numbered from 1 under the section."""
    for sections in placed.values():
        for section in sections:
            section.citation_list = number_citations(
                [{'citations': [citation_entry(c) for c in (section.citations.all() if section.pk else ())]}]
            )[0]['citations']
    return placed


@require_safe
def view_zone(request, short_name):
    """
    Displays the /zones/view/<short_name> page: one reference document with what the site knows about the zone, in
    the Project 1999 Wiki's zone page order (a facts box, Map, Camps, Dangers, Benefits, Traveling To and From,
    "What's in this zone?", the site's quests its last part) with the site's History and lore and How this zone
    changed after it. The game
    data comes from zones.reference, cached; the site's own records (the zone guide, quests, patch history) are read
    on every request, so edits to them show at once.

    Its address takes ?loc=y,x[,z] (mark that /loc on the map) or ?npc=<id> (mark the NPC's spawn points), with #map
    to open at the map, and ?helpers=1 (show the invisible helper NPCs). Rows have permanent anchors: #npc-<id>,
    #spawn-<spawn2 id>, #item-<id>, #ground-<id>, #merchant-<npc id>, #exit-<zone_points id>, #flag-<name>.

    :param request: Http request
    :param short_name: a zone short_name
    :return: Http response
    """
    data, moved = _zone_or_redirect(request, short_name, 'zones:view')
    if moved:
        return moved
    zone = data['zone']
    short_name = data['short_name']
    show_helpers = request.GET.get('helpers') == '1'
    shown = data if show_helpers else without_helpers(data)

    guide = ZoneGuide.objects.filter(short_name=short_name).prefetch_related(
        'sections__citations__patch', 'facts', 'changes__citations__patch').first()
    placed = section_citations(guide_placed([s for s in guide.sections.all() if s.shows] if guide else []))
    facts = [f for f in guide.facts.all() if f.shows] if guide else []

    npc_ids = {npc['id'] for npc in data['npcs']}
    zone_quests = zone_quests_for(request, short_name, {npc['id']: npc['name'] for npc in data['npcs']})
    for quest in zone_quests:
        quest.npcs_here = [n for n in quest.related_npcs.all() if n.npc_id in npc_ids]
    quests_starting = [q for q in zone_quests if q.starting_zone == short_name]
    quests_involving = [q for q in zone_quests if q.starting_zone != short_name]
    quest_published_count = sum(1 for q in zone_quests if q.status == 'published')
    zone_patch_history = list(
        ZonePatchHistory.objects
        .filter(zone_short_name=short_name)
        .select_related('patch')
        .order_by('patch__patch_date')
    )
    marks = map_marks(request, data)

    # "What's in this zone?": the game data, one tab each, then the quests the site documents (static/js/
    # zone-reference.js; one after another without JavaScript and on paper). #quests opens the Quests tab.
    panels = [
        ('npcs', 'NPCs', bool(shown['npcs']) or bool(data['helper_npcs'])),
        ('spawn-points', 'Spawn points', bool(shown['spawn_points'])),
        ('items', 'Items and loot', bool(shown['items'])),
        ('ground-spawns', 'Ground spawns', bool(data['ground_spawns'])),
        ('fishing-foraging', 'Fishing and foraging', bool(data['fishing'] or data['forage'])),
        ('merchants', 'Merchants', bool(shown['merchants'])),
        ('quests', 'Quests', bool(zone_quests) or request.user.is_staff),
    ]
    # Sections in reading order, the Project 1999 Wiki's zone page order with the site's own sections after it; a
    # section without data is left out, and so is its line in the contents. The overview is the text under the title.
    sections = [
        ('maps', 'Map', True),
        ('camps', 'Camps', bool(placed['camps'])),
        ('dangers', 'Dangers', bool(placed['dangers'])),
        ('benefits', 'Benefits', bool(placed['benefits'])),
        ('travel', 'Traveling To and From', bool(placed['travel'] or data['exits'] or data['entered_from'])),
        ('whats-in-this-zone', "What's in this zone?", any(shown_ for _, _, shown_ in panels)),
        ('lore', 'History and lore', bool(placed['lore'])),
        ('changes', 'How this zone changed', True),
    ]
    wiki_url = settings.WIKI_ZONE_URL.format(short_name=short_name) if settings.WIKI_ZONE_URL else ''
    downloads = OrderedDict((name.replace('-', '_'), reverse('zones:table', args=[short_name, name]))
                            for name in exports.TABLES)
    downloads_json = OrderedDict((name.replace('-', '_'), reverse('zones:table_json', args=[short_name, name]))
                                 for name in exports.TABLES)

    return render(request=request,
                  template_name="zones/view_zone.html",
                  context={"zone": zone,
                           "ref": shown,
                           "all_ref": data,
                           "show_helpers": show_helpers,
                           "templates_version": TEMPLATES_VERSION,
                           "helper_races": HELPER_RACES,
                           "CACHE_SECONDS": CACHE_SECONDS,
                           "guide": guide,
                           "placed": placed,
                           "facts": facts,
                           "rules": zone_rules(zone),
                           "expansion_label": era_name(zone['expansion']) if zone['expansion'] in ERA_SHORT_NAMES
                           else None,
                           "contents": [(anchor, title) for anchor, title, shown_ in sections if shown_],
                           "shows": {anchor for anchor, _, shown_ in sections + panels if shown_},
                           "wiki_url": wiki_url,
                           "page_url": page_url(short_name),
                           "json_url": reverse('zones:json', args=[short_name]),
                           "downloads": downloads,
                           "downloads_json": downloads_json,
                           # an Era column only where a row has eras or content flags of its own
                           "era_column": {key: any(row['era']['own'] for row in shown[key])
                                          for key in ('npcs', 'spawn_points', 'exits', 'ground_spawns')},
                           "spawn_notes_column": any(p['notes'] for p in shown['spawn_points']),
                           "zem": zone_zem(zone),
                           "marks": marks,
                           "marks_data": {k: v for k, v in marks.items() if k not in ('outline', 'figure')}
                           if marks else None,
                           "zone_quests": zone_quests,
                           "quests_starting": quests_starting,
                           "quests_involving": quests_involving,
                           "quest_published_count": quest_published_count,
                           "quest_draft_count": len(zone_quests) - quest_published_count,
                           "zone_changes": zone_changes(guide, zone_patch_history), })


# -- data files -------------------------------------------------------------------------------------------------

def _release():
    """The latest TAKP release recorded as loaded (zones.GameDataRelease), as the downloads cite it; None if none."""
    release = GameDataRelease.latest_recorded()
    if release is None:
        return None
    return {'label': release.label or str(release), 'release_date': release.release_date, 'commit': release.commit,
            'sha256': release.sha256, 'source_url': release.source_url, 'loaded_at': release.loaded_at}


def _source(data, short_name):
    """Where a data file comes from, for citing it."""
    release = _release()
    return {
        'page': page_url(short_name),
        'site': settings.SITE_NAME,
        'game_data': "The game database's TAKP tables, read as TAKP's server (EQMacEmu/Server) reads them",
        'takp_release': release,
        'takp_release_note': (f"{release['label']}, as recorded when it was loaded" if release else
                              "Not recorded: the game database doesn't store which TAKP release it holds."),
        'game_tables_created': data.get('tables_created'),
        'generated': data.get('built'),
    }


def _published_quests(request, data):
    quests = zone_quests_for(request, data['short_name'], {n['id']: n['name'] for n in data['npcs']},
                             drafts=False)
    return list(exports.quest_rows(quests, data['short_name'], {n['id'] for n in data['npcs']}))


def _table_rows(request, data, table):
    if table == 'quests':
        return _published_quests(request, data)
    return list(exports.TABLES[table][1](data))


@require_safe
def zone_table(request, short_name, table):
    """/zones/view/<short_name>/<table>.csv: one of the page's tables as CSV (zones.exports)."""
    if table not in exports.TABLES:
        raise Http404(f'A zone page has no table {table!r}.')
    data, moved = _zone_or_redirect(request, short_name, 'zones:table', table=table)
    if moved:
        return moved
    short_name = data['short_name']
    source = _source(data, short_name)
    rows = _table_rows(request, data, table)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'inline; filename="{short_name}-{table}.csv"'
    response['Link'] = f'<{source["page"]}>; rel="canonical"'
    created = source['game_tables_created']
    response.write(f'# {data["zone"]["long_name"]} ({short_name}), {exports.TABLES[table][0]}. Page: {source["page"]}'
                   f'. Game data: {source["takp_release"]["label"] if source["takp_release"] else "TAKP release not recorded"}; tables created '
                   f'{created.isoformat() if created else "unknown"}. Generated '
                   f'{source["generated"].isoformat() if source["generated"] else "unknown"}.\r\n')
    if rows:
        writer = csv.DictWriter(response, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return response


def zone_table_json(request, short_name, table):
    """/zones/view/<short_name>/<table>.json: one of the page's tables as JSON, the same rows as its CSV."""
    if table not in exports.TABLES:
        raise Http404(f'A zone page has no table {table!r}.')
    data, moved = _zone_or_redirect(request, short_name, 'zones:table_json', table=table)
    if moved:
        return moved
    short_name = data['short_name']
    source = _source(data, short_name)
    payload = {'source': dict(source, table=exports.TABLES[table][0]), 'rows': _table_rows(request, data, table)}
    response = JsonResponse(payload, encoder=DjangoJSONEncoder, json_dumps_params={'ensure_ascii': False})
    response['Link'] = f'<{source["page"]}>; rel="canonical"'
    return response


def _plain(value):
    """Cached data as JSON can hold it: sets as sorted lists."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items() if k != 'cache_key'}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    return value


def _changes_json(short_name):
    """"How this zone changed" as the page lists it, for the JSON download."""
    guide = ZoneGuide.objects.filter(short_name=short_name).prefetch_related('changes__citations__patch').first()
    history = ZonePatchHistory.objects.filter(zone_short_name=short_name).select_related('patch') \
        .order_by('patch__patch_date')
    site = settings.SITE_URL.rstrip('/')
    return [{'kind': e['kind'], 'date': e['date'], 'expansion': e['expansion_name'] or None, 'summary': e['summary'],
             'note': e['note'] or None,
             'citations': [{'n': c['n'], 'text': c['text'], 'patch_slug': c['patch_slug'],
                            'url': (site + c['url']) if c['url'].startswith('/') else (c['url'] or None)}
                           for c in e['citations']]}
            for e in zone_changes(guide, list(history))]


@require_safe
def zone_json(request, short_name):
    """/zones/view/<short_name>.json: the zone's whole reference, every table as the CSVs have it."""
    data, moved = _zone_or_redirect(request, short_name, 'zones:json')
    if moved:
        return moved
    short_name = data['short_name']
    zone = dict(data['zone'])
    payload = {
        'source': dict(_source(data, short_name),
                       csv={name: f"{settings.SITE_URL.rstrip('/')}{reverse('zones:table', args=[short_name, name])}"
                            for name in exports.TABLES}),
        'zone': dict(zone, eras=data['zone_era_text'] or 'every era',
                     castdungeon_note="Stored in TAKP's data; TAKP's server doesn't use it"),
        'zem': _plain(zem.takp_zem(zone)),
        'content_flags': data['content_flags'],
        'changes': _changes_json(short_name),
        'tables': {name: _table_rows(request, data, name) for name in exports.TABLES},
    }
    response = JsonResponse(payload, encoder=DjangoJSONEncoder, json_dumps_params={'ensure_ascii': False})
    response['Link'] = f'<{payload["source"]["page"]}>; rel="canonical"'
    return response


# -- ZEM ---------------------------------------------------------------------------------------------------------

@require_safe
def zem_page(request):
    """/zones/zem: every zone's experience modifier, TAKP's by era first, then the values recorded for other servers."""
    zones = list(Zone.objects.order_by('long_name', 'short_name')
                 .values('short_name', 'long_name', 'expansion', 'zone_exp_multiplier',
                         zoneidnumber=F('zone_id_number')))
    recorded = {}
    for value in ZoneExperienceModifier.objects.all():
        recorded.setdefault(value.zone_short_name, []).append(value)
    servers = sorted({v.server for values in recorded.values() for v in values})
    rows = []
    for zone in zones:
        values = recorded.get(zone['short_name'], [])
        expansion = zone['expansion']
        rows.append({'zone': zone, 'takp': zem.takp_zem(zone),
                     'expansion': ERA_SHORT_NAMES.get(expansion, 'Every expansion on' if expansion == ALL_ON
                                                      else f'Expansion {expansion}'),
                     'servers': [[v for v in values if v.server == server] for server in servers]})
    return render(request, 'zones/zem.html', {'rows': rows, 'servers': servers, 'zem_source': zem,
                                              'era_names': [ERA_SHORT_NAMES[e] for e in zem.ERAS_BEFORE_POP]})
