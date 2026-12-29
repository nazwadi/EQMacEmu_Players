"""
Whether pages show only the game server's current expansion, or everything in the game database.

What the server's rules allow, from the TAKP server source:

- The current expansion is rule Expansion:CurrentExpansion of the "default" ruleset, used only when it is between
  Classic (0) and MaxId; otherwise every expansion is on (WorldContentService::SetExpansionContext,
  common/content/world_content_service.cpp). 0 Classic, 1 Kunark, 2 Velious, 3 Luclin, 4 Planes of Power
  (Expansion::ExpansionNumber, common/content/world_content_service.h).
- The level cap is rule Character:MaxLevel of the ruleset the server loads: the one the `variables` row RuleSet
  names, else "default" (world/world_boot.cpp). A rule a ruleset leaves out has its default from
  common/ruletypes.h.
- Rows of merchantlist, spawn2, spawnentry and other tables are kept only if ContentFilterCriteria::apply passes
  them (common/repositories/criteria/content_filter_criteria.h), using the content_flags table's enabled and
  disabled flags (WorldContentService::GetContentFlagsEnabled / GetContentFlagsDisabled).
- A player can't zone into a zone whose zone.expansion is above the current expansion (Client::Handle_OP_ZoneChange,
  zone/zoning.cpp).

Visitors choose with the EXPANSION_COOKIE cookie: "all", "current" (the server's rules) or an era, "era-0" (Classic)
to "era-4" (Planes of Power), for researching one period on any site, whatever its server's rules. An era filters as
a TAKP server set to that expansion would: by min/max_expansion, zone.expansion and the server's content flags, with
no level cap. Without a cookie, pages follow settings.EXPANSION_DEFAULT_VIEW, which is "all": the archive shows
everything unless someone chooses otherwise, and a filtered page says so (templates/includes/expansion_switch.html).
Settings CURRENT_EXPANSION and MAX_PLAYER_LEVEL, when set, are used instead of the game database's rules.
"""
import time
from dataclasses import dataclass

from django.conf import settings
from django.db import DatabaseError, connections

EXPANSION_ALL = -1
EXPANSION_FILTER_MAX = 99  # Expansion::EXPANSION_FILTER_MAX: what "all" compares min/max_expansion with
EXPANSION_NAMES = {
    0: 'Classic',
    1: 'The Ruins of Kunark',
    2: 'The Scars of Velious',
    3: 'The Shadows of Luclin',
    4: 'The Planes of Power',
}  # Expansion::ExpansionNames
EXPANSION_MAX_ID = 5  # Expansion::MaxId
PLANES_OF_POWER = 4

RULE_DEFAULTS = {'Expansion:CurrentExpansion': EXPANSION_ALL, 'Character:MaxLevel': 65}  # common/ruletypes.h

EXPANSION_COOKIE = 'expansion_view'
SHOW_ALL = 'all'
SHOW_CURRENT = 'current'
ERA_PREFIX = 'era-'
ERA_SHORT_NAMES = {0: 'Classic', 1: 'Kunark', 2: 'Velious', 3: 'Luclin', 4: 'Planes of Power'}

CACHE_SECONDS = 600


@dataclass(frozen=True)
class ServerContent:
    """The content the game server's rules switch on."""
    expansion: int  # EXPANSION_ALL, or 0-4
    max_level: int
    flags_enabled: tuple = ()
    flags_disabled: tuple = ()

    @property
    def all_expansions(self):
        return self.expansion == EXPANSION_ALL

    @property
    def caps_level(self):
        """True when the level cap is below TAKP's default, 65."""
        return self.max_level < RULE_DEFAULTS['Character:MaxLevel']

    @property
    def restricts(self):
        """True when the rules leave something out: an expansion, or levels above the cap."""
        return not self.all_expansions or self.caps_level

    @property
    def expansion_name(self):
        return 'All expansions' if self.all_expansions else EXPANSION_NAMES.get(self.expansion, f'Expansion {self.expansion}')

    @property
    def filter_expansion(self):
        """The number ContentFilterCriteria compares min_expansion and max_expansion with."""
        return EXPANSION_FILTER_MAX if self.all_expansions else self.expansion

    def allows_expansion(self, expansion):
        """False only for an expansion known to come after the current one; None (not known) is allowed."""
        return self.all_expansions or expansion is None or expansion <= self.expansion

    def allows_level(self, level):
        return level is None or level <= self.max_level

    def filter_sql(self, table):
        """
        ContentFilterCriteria::apply for one table, as SQL with %s parameters: (sql starting with AND, params).
        """
        p = f'{table}.'
        sql = (f' AND ({p}min_expansion <= %s OR {p}min_expansion = -1)'
               f' AND ({p}max_expansion >= %s OR {p}max_expansion = -1)')
        params = [self.filter_expansion, self.filter_expansion]
        enabled = disabled = ''
        if self.flags_enabled:
            enabled = f" OR CONCAT(',', {p}content_flags, ',') REGEXP %s"
            params.append(_flags_regexp(self.flags_enabled))
        if self.flags_disabled:
            disabled = f" OR CONCAT(',', {p}content_flags_disabled, ',') REGEXP %s"
        sql += f" AND (({p}content_flags IS NULL OR {p}content_flags = ''){enabled})"
        sql += f" AND (({p}content_flags_disabled IS NULL OR {p}content_flags_disabled = ''){disabled})"
        if self.flags_disabled:
            params.append(_flags_regexp(self.flags_disabled))
        return sql, params

    def zone_sql(self, table='zone'):
        """A player can zone in only where zone.expansion is at most the current expansion."""
        if self.all_expansions:
            return '', []
        return f' AND {table}.expansion <= %s', [self.expansion]


def _flags_regexp(flags):
    return ',(' + '|'.join(flags) + '),'


_cache = {'at': 0.0, 'value': None}


def server_content():
    """
    The game server's current expansion, level cap and content flags, read at most every CACHE_SECONDS; None if the
    game database can't be read.
    """
    now = time.monotonic()
    if _cache['value'] is None or now - _cache['at'] > CACHE_SECONDS:
        try:
            _cache['value'] = _read_server_content()
        except DatabaseError:
            return None
        _cache['at'] = now
    return _cache['value']


def _rule(cursor, ruleset_name, rule_name):
    cursor.execute("""SELECT rv.rule_value FROM rule_values rv JOIN rule_sets rs ON rs.ruleset_id = rv.ruleset_id
                      WHERE rs.name = %s AND rv.rule_name = %s""", [ruleset_name, rule_name])
    row = cursor.fetchone()
    return int(row[0]) if row else RULE_DEFAULTS[rule_name]


def _read_server_content():
    with connections['game_database'].cursor() as cursor:
        expansion = _rule(cursor, 'default', 'Expansion:CurrentExpansion')
        if not 0 <= expansion <= EXPANSION_MAX_ID:
            expansion = EXPANSION_ALL
        cursor.execute("SELECT value FROM variables WHERE varname = 'RuleSet'")
        row = cursor.fetchone()
        ruleset = row[0] if row else 'default'
        cursor.execute("SELECT name FROM rule_sets WHERE name = %s", [ruleset])
        if cursor.fetchone() is None:
            ruleset = 'default'  # "Failed to load ruleset, falling back to defaults"
        max_level = _rule(cursor, ruleset, 'Character:MaxLevel')
        cursor.execute("SELECT flag_name, enabled FROM content_flags ORDER BY flag_name")
        flags = cursor.fetchall()
    configured_expansion = getattr(settings, 'CURRENT_EXPANSION', None)
    configured_level = getattr(settings, 'MAX_PLAYER_LEVEL', None)
    return ServerContent(
        expansion=expansion if configured_expansion is None else configured_expansion,
        max_level=max_level if configured_level is None else configured_level,
        flags_enabled=tuple(name for name, enabled in flags if enabled),
        flags_disabled=tuple(name for name, enabled in flags if not enabled),
    )


def era_value(era):
    """The cookie value for an era: era-0 (Classic) to era-4 (Planes of Power)."""
    return f'{ERA_PREFIX}{era}'


def chosen_view(request):
    """SHOW_ALL, SHOW_CURRENT or an era's value, from the visitor's cookie; None if they haven't chosen."""
    chosen = request.COOKIES.get(EXPANSION_COOKIE)
    if chosen in (SHOW_ALL, SHOW_CURRENT) or chosen in {era_value(e) for e in EXPANSION_NAMES}:
        return chosen
    return None


def chosen_era(request):
    """The era the visitor chose (0-4), or None."""
    chosen = chosen_view(request) or ''
    return int(chosen[len(ERA_PREFIX):]) if chosen.startswith(ERA_PREFIX) else None


def era_content(era):
    """What a TAKP server set to this expansion shows: its expansion, no level cap, the server's content flags."""
    content = server_content()
    return ServerContent(expansion=era, max_level=RULE_DEFAULTS['Character:MaxLevel'],
                         flags_enabled=content.flags_enabled if content else (),
                         flags_disabled=content.flags_disabled if content else ())


def default_view():
    """settings.EXPANSION_DEFAULT_VIEW: SHOW_ALL (the default) or SHOW_CURRENT."""
    return SHOW_CURRENT if getattr(settings, 'EXPANSION_DEFAULT_VIEW', SHOW_ALL) == SHOW_CURRENT else SHOW_ALL


def shows_all(request):
    """
    True when nothing is filtered: the visitor chose every expansion, or chose the server's expansion (or hasn't
    chosen, and the site's default is the server's expansion) and the server's rules switch everything on.
    """
    if chosen_era(request) is not None:
        return False
    if (chosen_view(request) or default_view()) == SHOW_ALL:
        return True
    content = server_content()
    return content is None or not content.restricts


def content_filter(request):
    """
    The ServerContent to filter by, or None to show everything: the visitor shows all expansions, or the server's
    expansion when its rules switch everything on (or the game database can't be read).
    """
    era = chosen_era(request)
    if era is not None:
        return era_content(era)
    if shows_all(request):
        return None
    return server_content()


def expansion_view(request):
    """
    What a page's expansion switch shows:
    {'showing_all': bool, 'chosen': whether the visitor chose (else the site's default applies),
     'selected': the option shown as chosen, 'era': the era chosen or None,
     'content': the ServerContent filtered by, or the server's when nothing is filtered (may be None),
     'server': the server's ServerContent when its rules leave something out (the "Server's expansion" option), else None,
     'eras': [(value, name)], 'cookie', 'all', 'current'}.
    """
    server = server_content()
    restricting = server if server is not None and server.restricts else None
    era = chosen_era(request)
    showing_all = shows_all(request)
    if era is not None:
        selected = era_value(era)
    elif showing_all:
        selected = SHOW_ALL
    else:
        selected = SHOW_CURRENT
    return {'showing_all': showing_all,
            'chosen': chosen_view(request) is not None,
            'selected': selected, 'era': era,
            'content': content_filter(request) or server,
            'server': restricting,
            'eras': [(era_value(e), name) for e, name in ERA_SHORT_NAMES.items()],
            'cookie': EXPANSION_COOKIE, 'all': SHOW_ALL, 'current': SHOW_CURRENT}
