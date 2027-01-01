"""
Topic tags found from a patch message's words.

Migration 0006 tagged the messages on the site when tags were introduced, with its own frozen copy of
these patterns. Migration 0018 added Bug Fixes where the corrected rule (fix, correct) matches and the
first one (fixed?, corrected?, which missed "fix" and "correct") did not. Migration 0086 added four topics
(Alternate Advancement, NPCs, Quests & Events, Progression Servers), each from the words the patch notes' own
section headings use, and retired New Content. Migration 0087 added the plural words of five topics ("zones",
"spells", "items", "tradeskills", "fixes"), which matched nothing before. Migration 0088 took Server
Infrastructure from the messages where "server" only names a ruleset server, the server select screen or where a
change was made ("server-side"). The importer tags the messages it adds, and the tag_patches command tags any
message left without tags. Tags are only ever added, so tags an admin removed by hand on a tagged message stay
removed.

Only patch history is tagged (patches, hotfixes and change notices): a topic says what a change was about, and
context (news, press releases and developer posts) states no change. Context messages tagged before this rule
keep their tags.

What each topic is for, when a "Wrong topic" report or a hand edit needs a judgement (topics overlap by design):

- Bug Fixes: a change that corrects something broken.
- Class Changes: changes that name a class.
- Spells: spells, songs, resists and mana.
- Alternate Advancement: AA abilities, AA points and AA experience. An AA that changes a spell effect is also
  Spells, and one that names a class is also Class Changes.
- Items: items, loot, weapons, armor and containers.
- Zones: places: zones, dungeons, instances, zone lines, zone stability. "If you zone" isn't about a zone.
- NPCs: non-player characters themselves: their stats, behaviour, spawns, loot, faction, dialogue and the
  experience they give. Not an NPC only named as the target of a change to something else (a spell, a pet, a
  window, a crash). An NPC's place is Zones; an NPC in a quest or mission is also Quests & Events.
- Quests & Events: quests, tasks, missions, heritage and epic quests, and live, holiday and anniversary events,
  as the patch notes' "Quests & Events" heading groups them. An expansion's launch or the beta is the era, not a
  topic.
- Tradeskills: tradeskills and their recipes.
- PvP: player versus player.
- UI: the interface: windows, hotkeys and chat commands.
- Progression Servers: time-locked progression servers: their rules, unlocks and polls.
- Server Infrastructure: running the servers: downtime, maintenance, restarts, merges, transfers, stability and
  lag. A ruleset server, the server select screen and "server-side" are not it.
"""
import re

PATCH_TAGS = [
    ('bug-fixes',     'Bug Fixes'),
    ('class-changes', 'Class Changes'),
    ('spells',        'Spells'),
    ('alternate-advancement', 'Alternate Advancement'),
    ('items',         'Items'),
    ('zones',         'Zones'),
    ('npcs',          'NPCs'),
    ('quests-and-events', 'Quests & Events'),
    ('tradeskills',   'Tradeskills'),
    ('pvp',           'PvP'),
    ('ui',            'UI'),
    ('progression-servers', 'Progression Servers'),
    ('server-infrastructure', 'Server Infrastructure'),
]

# Topics whose slug (the name in their address, /patch/topic/<slug>/) changed in migration 0079 so it matches the
# topic's label, by old slug. The old addresses (/patch/tag/<old>/) and ?tag=<old> links still work: they redirect
# or are read as the new slug. Migrations before 0079 use the old slugs.
RENAMED_TOPICS = {
    'bugfix': 'bug-fixes',
    'content': 'new-content',
    'class_changes': 'class-changes',
    'server': 'server-infrastructure',
}

# Topics migration 0086 retired, by slug, with their names. Their addresses (/patch/topic/<slug>/, and
# /patch/tag/<old>/ before that) move for good to the topics page.
RETIRED_TOPICS = {
    'new-content': 'New Content',
}


def current_topic_slug(slug: str) -> str:
    """A topic's slug now: the new one for a slug renamed in 0079, else slug as given."""
    return RENAMED_TOPICS.get(slug, slug)


def is_retired(slug: str) -> bool:
    """Whether slug (or the slug it was renamed to) names a topic that was retired."""
    return current_topic_slug(slug) in RETIRED_TOPICS


def _words(*words: str) -> re.Pattern:
    """Any of these words or phrases, as whole words in any letter case."""
    return re.compile(r'\b(' + '|'.join(words) + r')\b', re.IGNORECASE)


TAG_PATTERNS = {
    'bug-fixes':     _words('bug', 'fix', 'fixed', 'correct', 'corrected', 'crash', 'fixes', 'bugs', 'crashes'),
    'class-changes': _words('warrior', 'monk', 'paladin', 'shadow knight', 'druid', 'cleric', 'shaman', 'bard',
                            'rogue', 'wizard', 'magician', 'enchanter', 'necromancer', 'ranger', 'beastlord',
                            'berserker'),
    'spells':        _words('spell', 'resist', 'mana', 'spells', 'resists'),
    'alternate-advancement': _words('aa', 'aas', 'alternate advancement', 'alternate ability',
                                    'alternate abilities'),
    'items':         _words('item', 'loot', 'weapon', 'armor', 'container', 'items', 'weapons', 'containers'),
    'zones':         _words('zone', 'dungeon', 'instance', 'zones', 'dungeons', 'instances'),
    'npcs':          _words('npc', 'npcs'),
    'quests-and-events': _words('quest', 'quests', 'task', 'tasks', 'mission', 'missions', 'live event',
                                'live events', 'holiday event', 'holiday events', 'anniversary event',
                                'anniversary events'),
    'tradeskills':   _words('tradeskill', 'smithing', 'tailoring', 'pottery', 'brewing', 'fletching', 'baking',
                            'jewelry', 'research', 'tradeskills'),
    'pvp':           _words('pvp', 'player vs player'),
    'ui':            _words('interface', 'ui', 'hotkey', 'chat command'),
    'progression-servers': _words('progression server', 'progression servers', 'time-locked progression',
                                  'time locked progression'),
    'server-infrastructure': _words('server', 'downtime', 'maintenance', 'restart'),
}

# Words that don't count for a topic though they contain one of its words: "task bar" is the desktop's, not a task
TAG_EXCEPTIONS = {
    'quests-and-events': _words('task bar', 'task bars'),
}


def _counted_text(slug: str, text: str) -> str:
    """The text a topic's words are looked for in: text without that topic's exceptions."""
    exception = TAG_EXCEPTIONS.get(slug)
    return exception.sub(' ', text) if exception else text


def tag_slugs_for(text: str) -> list[str]:
    """The slugs of the tags whose words appear in text."""
    return [slug for slug, pattern in TAG_PATTERNS.items() if pattern.search(_counted_text(slug, text or ''))]


def autotag(messages) -> int:
    """Add the matching tags to each patch history message, skipping context; returns how many tag links were added."""
    from patch.models import PATCH_HISTORY, PatchTag, collection_of

    tags = {}
    for slug, name in PATCH_TAGS:
        tags[slug], _ = PatchTag.objects.get_or_create(slug=slug, defaults={'name': name})
    added = 0
    for message in messages:
        if collection_of(message.patch_type) != PATCH_HISTORY:
            continue
        slugs = tag_slugs_for(message.body_plaintext)
        if slugs:
            message.tags.add(*(tags[slug] for slug in slugs))
            added += len(slugs)
    return added


def _listed_words(pattern: re.Pattern) -> list[str]:
    """
    The words a pattern made by _words (or in its form) looks for: a list of alternatives between word
    boundaries; an alternative ending in "?" makes its last letter optional ("fixed?" is "fixe" or "fixed").
    """
    inner = pattern.pattern.removeprefix(r'\b(').removesuffix(r')\b')
    words = []
    for alternative in inner.split('|'):
        if alternative.endswith('?'):
            words += [alternative[:-2], alternative[:-1]]
        else:
            words.append(alternative)
    return words


def tag_keywords() -> dict[str, list[str]]:
    """The words each tag looks for, read from TAG_PATTERNS so the topics page always shows the rules in use."""
    return {slug: _listed_words(pattern) for slug, pattern in TAG_PATTERNS.items()}


def tag_exception_words() -> dict[str, list[str]]:
    """The words that don't count for a topic (TAG_EXCEPTIONS), for the topics page."""
    return {slug: _listed_words(pattern) for slug, pattern in TAG_EXCEPTIONS.items()}
