"""View for the Planes of Power flag checker; the rules live in characters/pop_flags.py."""
from django.conf import settings
from django.db import connections
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.views.decorators.vary import vary_on_cookie

from characters import pop_flags
from characters.utils import get_owned_characters
from common.expansion import content_filter, expansion_view
from common.models.characters import Characters
from common.utils import valid_game_account_owner

# A full Seer log is a few kilobytes; anything past this is not Seer output.
MAX_SEER_TEXT = 100_000


def _zone_names():
    """short name, long name and minimum level of the zones on the page, from the game database's zone table."""
    placeholders = ', '.join(['%s'] * len(pop_flags.ZONE_IDS))
    with connections['game_database'].cursor() as cur:
        cur.execute(
            f"SELECT zoneidnumber, short_name, long_name, min_level FROM zone WHERE zoneidnumber IN ({placeholders})",
            list(pop_flags.ZONE_IDS),
        )
        return {row[0]: {'short_name': row[1], 'long_name': row[2], 'min_level': row[3]} for row in cur.fetchall()}


def _zones_past_expansion(expansion: int):
    """Long names of the page's zones whose zone.expansion is above expansion: a player can't enter them."""
    placeholders = ', '.join(['%s'] * len(pop_flags.ZONE_IDS))
    with connections['game_database'].cursor() as cur:
        cur.execute(
            f"SELECT long_name FROM zone WHERE zoneidnumber IN ({placeholders}) AND expansion > %s ORDER BY zoneidnumber",
            [*pop_flags.ZONE_IDS, expansion],
        )
        return [row[0] for row in cur.fetchall()]


def _character_flags(character_id: int):
    """
    PoP qglobals and zone flags for one character.

    Flag scripts write qglobals with option 5 (npcid 0, zoneid 0) and no
    expiry; the server ignores expired rows (zone/qglobals.cpp), so this does
    too.
    """
    names = pop_flags.ALL_FLAGS
    placeholders = ', '.join(['%s'] * len(names))
    with connections['game_database'].cursor() as cur:
        cur.execute(
            f"SELECT name, value FROM quest_globals "
            f"WHERE charid = %s AND npcid = 0 AND zoneid = 0 AND name IN ({placeholders}) "
            f"AND (expdate IS NULL OR expdate > UNIX_TIMESTAMP())",
            [character_id] + list(names),
        )
        state = pop_flags.state_from_rows(cur.fetchall())
        zone_placeholders = ', '.join(['%s'] * len(pop_flags.ZONE_IDS))
        cur.execute(
            f"SELECT zoneID FROM character_zone_flags WHERE id = %s AND zoneID IN ({zone_placeholders})",
            [character_id] + list(pop_flags.ZONE_IDS),
        )
        zone_flags = {row[0] for row in cur.fetchall()}
    return state, zone_flags


def _parse_level(value):
    try:
        level = int(value)
    except (TypeError, ValueError):
        return None
    return level if 1 <= level <= 65 else None


@require_http_methods(["GET", "HEAD", "POST"])
@vary_on_cookie
def pop_flags_checker(request: HttpRequest) -> HttpResponse:
    """
    Planes of Power flag checker.

    POST: pasted Seer Mal Nae`Shi output and/or ticked Seer lines, plus an
    optional level.  GET ?character=<name>: a logged-in user's own character,
    read from quest_globals and character_zone_flags, while the characters tool is on (GAME_SERVER_TOOLS).
    """
    load_characters = 'characters' in settings.GAME_SERVER_TOOLS
    owned_character_names = []
    if request.user.is_authenticated and load_characters:
        for account in get_owned_characters(request.user.username).values():
            owned_character_names.extend(account['characters'].keys())
        owned_character_names.sort()

    context = {
        'owned_character_names': owned_character_names,
        'loaded_character': None,
        'load_error': None,
        'seer_text': '',
        'level': None,
        'matched': [],
        'result': None,
        'mode': None,
    }
    checked = []

    if request.method == 'POST':
        seer_text = request.POST.get('seer_text', '')[:MAX_SEER_TEXT]
        checked = [key for key in request.POST.getlist('phrase') if key in pop_flags.PHRASES_BY_KEY]
        level = _parse_level(request.POST.get('level'))
        matched = pop_flags.match_phrases(seer_text)
        keys = list(dict.fromkeys(matched + checked))
        context.update({
            'seer_text': seer_text,
            'level': level,
            'matched': [pop_flags.PHRASES_BY_KEY[key] for key in matched],
            'result': pop_flags.evaluate(pop_flags.state_from_phrases(keys), level=level, from_seer=True),
            'mode': 'seer',
        })
        checked = keys

    elif request.GET.get('character') and load_characters:
        character_name = request.GET['character']
        character = Characters.objects.filter(name=character_name).first()
        if not request.user.is_authenticated:
            context['load_error'] = 'Log in to load one of your characters.'
        elif character is None or not valid_game_account_owner(request.user.username, str(character.account_id)):
            context['load_error'] = 'You can only load characters on your own game accounts.'
        else:
            state, zone_flags = _character_flags(character.id)
            context.update({
                'loaded_character': character.name,
                'level': character.level,
                'result': pop_flags.evaluate(state, zone_flags=zone_flags, level=character.level, from_seer=False),
                'mode': 'character',
            })

    if context['result']:
        names = _zone_names()
        for group in context['result']['zones']:
            for entry in group['zones']:
                entry['zone'] = names.get(entry['rule'].zone_id, {'short_name': entry['rule'].short_name,
                                                                  'long_name': entry['rule'].short_name,
                                                                  'min_level': None})

    context['expansion_view'] = expansion_view(request)
    content = content_filter(request)
    context['zones_past_expansion'] = (_zones_past_expansion(content.expansion)
                                       if content is not None and not content.all_expansions else [])
    context['zone_count'] = len(pop_flags.ZONE_IDS)
    context['phrase_groups'] = pop_flags.phrase_groups(checked)
    context['seer_script'] = pop_flags.SEER_SCRIPT
    return render(request=request, template_name='characters/pop_flags.html', context=context)
