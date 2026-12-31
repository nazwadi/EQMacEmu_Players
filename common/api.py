import re

from django.db import connections
from django.db.models import Q
from django.urls import reverse
from django.http import JsonResponse
from django.templatetags.static import static
from django.views.decorators.http import require_safe
from common.models.items import Items
from common.models.npcs import NPCTypes
from common.models.spells import SpellsNew
from common.models.zones import Zone
from common.models.faction import FactionList
from common.models.tradeskill import TradeskillRecipe
from common.templatetags.tradeskill_filters import tradeskill_filter
from npcs.templatetags import npc_filters
from patch.search import parse_query
from patch.models import PATCH_HISTORY_TYPES_SQL, PatchMessage
from patch.utils import patch_day, plain_text

def _patch_excerpt(text: str, query: str, width: int = 140) -> str:
    """About `width` characters of a patch message around the first word of the query it contains."""
    text = plain_text(text)
    words = re.findall(r"\w{3,}", query)
    match = re.search("|".join(re.escape(word) for word in words), text, re.IGNORECASE) if words else None
    if not match:
        return text[:width].rsplit(" ", 1)[0] + "…" if len(text) > width else text
    start = max(0, match.start() - width // 3)
    if start:
        start = text.find(" ", start) + 1 or start  # begin on a word boundary
    end = min(len(text), start + width)
    if end < len(text):
        end = text.rfind(" ", start, end) if text.rfind(" ", start, end) > start else end
    return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")


def _patch_result(patch: PatchMessage, query: str) -> dict:
    day = patch_day(patch.patch_date)
    return {
        'id': patch.id,
        'name': patch.title,
        'url': reverse('patch:view', kwargs={'slug': patch.slug}),
        'date': f"{day:%b} {day.day}, {day.year}",
        'excerpt': _patch_excerpt(patch.body_plaintext, query),
    }


@require_safe
def api_search(request):
    query = request.GET.get('q', '').strip()

    # Minimum 3 characters to protect database
    if len(query) < 3:
        return JsonResponse({'results': {}})

    # Search each category with LIMIT for performance
    results = {
        'items': [],
        'npcs': [],
        'spells': [],
        'zones': [],
        'factions': [],
        'recipes': [],
        'patches': [],
    }

    # Items search
    items = Items.objects.filter(Name__icontains=query)[:8]
    results['items'] = [{
        'id': item.id,
        'name': item.Name,
        'url': f'/items/view/{item.id}',
        'icon': item.icon,
        'icon_url': static(f'images/items/item_{item.icon}.png'),
    } for item in items]

    # NPCs search with space/underscore handling
    query_with_underscores = query.replace(' ', '_')
    query_with_spaces = query.replace('_', ' ')

    npcs = NPCTypes.objects.filter(
        Q(name__icontains=query) |
        Q(name__icontains=query_with_underscores) |
        Q(name__icontains=query_with_spaces)
    ).distinct()[:8]

    results['npcs'] = [{
        'id': npc.id,
        'name': npc.name.replace('_', ' '),
        'url': f'/npcs/view/{npc.id}',
        'level': npc.level,
        'race': npc_filters.npc_race(npc.race),
        'class': npc_filters.npc_class(npc.class_name),
        'body_type': npc_filters.body_type(npc.bodytype),
        'hp': npc.hp,
        'MR': npc.MR
    } for npc in npcs]

    # Spells search
    spells = SpellsNew.objects.filter(name__icontains=query)[:8]
    results['spells'] = [{
        'id': spell.id,
        'name': spell.name,
        'url': f'/spells/view/{spell.id}',
        'custom_icon': spell.custom_icon,
        'icon_url': static(f'images/icons/{spell.custom_icon}.gif'),
        'mana': spell.mana
    } for spell in spells]

    # Zones search - using short_name for URL since that's what your pattern suggests
    zones = Zone.objects.filter(long_name__icontains=query)[:8]
    results['zones'] = [{
        'id': zone.id,
        'name': zone.long_name,
        'url': f'/zones/view/{zone.short_name}',
        'short_name': zone.short_name
    } for zone in zones]

    # Factions search
    factions = FactionList.objects.filter(name__icontains=query)[:8]
    results['factions'] = [{
        'id': faction.id,
        'name': faction.name,
        'url': f'/factions/view/{faction.id}'
    } for faction in factions]

    # Recipes search
    recipes = TradeskillRecipe.objects.filter(name__icontains=query)[:8]
    results['recipes'] = [{
        'id': recipe.id,
        'name': recipe.name,
        'url': f'/recipes/view/{recipe.id}',
        'tradeskill': tradeskill_filter(recipe.tradeskill)
    } for recipe in recipes]

    # Patch notes search: the patch archive's own matching (every word must appear, phrases in quotes, -word
    # excluded), so the navbar finds what the archive's search finds, best matches first. Patch history only,
    # as the archive's search lists by default: no news, press releases or developer posts
    parsed = parse_query(query)
    patch_ids = []
    if parsed:
        where_sql, where_params = parsed.sql()
        relevance_sql, relevance_params = parsed.relevance_sql()
        with connections['default'].cursor() as cursor:
            cursor.execute(
                f"""SELECT id FROM patch_patchmessage
                   WHERE patch_type IN ({PATCH_HISTORY_TYPES_SQL}){where_sql}
                   ORDER BY {relevance_sql} DESC, patch_date DESC
                   LIMIT 8""",
                where_params + relevance_params)
            patch_ids = [row[0] for row in cursor.fetchall()]
    patches = PatchMessage.objects.only('title', 'slug', 'patch_date', 'body_plaintext').in_bulk(patch_ids)
    results['patches'] = [_patch_result(patches[i], query) for i in patch_ids if i in patches]

    return JsonResponse({'results': results})