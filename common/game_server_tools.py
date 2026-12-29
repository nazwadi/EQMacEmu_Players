"""
Game server tools: the parts of the site that serve a running TAKP server's players rather than the archive.

An operator running a TAKP server can offer all of them; a site that only archives the game (no server) can turn
them off, one by one or all together, with GAME_SERVER_TOOLS in .env (see .env.template and README.md):

    GAME_SERVER_TOOLS=all                  every tool (the default)
    GAME_SERVER_TOOLS=none                 none of them
    GAME_SERVER_TOOLS=characters,magelo    only these

A tool that is off answers 404 at every address it owns (GameServerToolsMiddleware), and its links in menus,
sidebars and other pages are hidden (templates test game_tools.<name>, set by site_context).

The database and archive (items, NPCs, zones, spells, factions, recipes, pets, quests, patch notes, the experience
calculator, the PoP Flags Checker's pasted-Seer mode, site accounts with their passwords, passkeys and MFA) are
not game server tools and are always on.

This module imports nothing from Django apps, so settings.py can use parse().
"""
from django.core.exceptions import ImproperlyConfigured

# name: what turning it off hides; the order is the order .env.template and README.md list them in
TOOLS = {
    'accounts': 'Game account management: creating, editing and deleting login server accounts, converting one to '
                'a trader account, and the server list. Site accounts (login, passkeys, MFA) stay.',
    'characters': 'Character pages and guild rosters, inventory search, and loading your own character into the '
                  'PoP Flags Checker (pasting Seer output stays).',
    'magelo': 'Magelo profiles (gear, keys, AAs, flags) and item wishlists.',
    'character_transfer': 'Character transfers between a player\'s game accounts.',
    'petitions': 'Player petitions and the staff petition queue.',
    'discovered_items': 'The discovered items list.',
    'dkp': 'Raid DKP: circuits, standings, raids and auctions.',
    'raid_scheduler': 'The raid schedule: the public board, scheduling raids and the calendar feed.',
}

# Whole apps (URL namespaces) that belong to one tool
APP_TOOLS = {
    'magelo': 'magelo',
    'character_transfer': 'character_transfer',
    'petitions': 'petitions',
    'dkp': 'dkp',
    'raid_scheduler': 'raid_scheduler',
}

# Single pages (namespace, URL name) that belong to a tool inside an app that otherwise stays on
URL_TOOLS = {
    ('accounts', 'create_account'): 'accounts',
    ('accounts', 'update_account'): 'accounts',
    ('accounts', 'delete_account'): 'accounts',
    ('accounts', 'convert_to_trader'): 'accounts',
    ('accounts', 'server_list'): 'accounts',
    ('accounts', 'inventory_search'): 'characters',
    ('characters', 'index'): 'characters',
    ('characters', 'list'): 'characters',
    ('characters', 'view'): 'characters',
    ('items', 'discovered'): 'discovered_items',
}


def parse(value):
    """The set of tool names GAME_SERVER_TOOLS turns on: 'all' (or unset), 'none', or comma-separated names."""
    value = (value or 'all').strip().lower()
    if value == 'all':
        return frozenset(TOOLS)
    if value == 'none':
        return frozenset()
    names = {name.strip() for name in value.split(',') if name.strip()}
    unknown = sorted(names - set(TOOLS))
    if unknown:
        raise ImproperlyConfigured(
            f"GAME_SERVER_TOOLS: unknown tool {', '.join(unknown)}. Use all, none, or any of: {', '.join(TOOLS)}")
    return frozenset(names)


def enabled(name):
    """Whether the game server tool name is on."""
    from django.conf import settings
    if name not in TOOLS:
        raise ValueError(f"Unknown game server tool: {name}")
    return name in settings.GAME_SERVER_TOOLS


def flags():
    """{tool name: on or off} for templates (game_tools.magelo, ...)."""
    from django.conf import settings
    return {name: name in settings.GAME_SERVER_TOOLS for name in TOOLS}


def tool_for(resolver_match):
    """The game server tool a resolved URL belongs to, or None for the archive and site accounts."""
    if resolver_match is None:
        return None
    namespace = resolver_match.namespace.split(':')[0] if resolver_match.namespace else ''
    return URL_TOOLS.get((namespace, resolver_match.url_name)) or APP_TOOLS.get(namespace)
