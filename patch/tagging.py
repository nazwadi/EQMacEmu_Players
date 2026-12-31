"""
Topic tags found from a patch message's words.

Migration 0006 tagged the messages on the site when tags were introduced, with its own frozen copy of
these patterns. Migration 0018 added Bug Fixes where the corrected rule (fix, correct) matches and the
first one (fixed?, corrected?, which missed "fix" and "correct") did not. The importer tags the messages it adds, and the tag_patches command tags any message
left without tags. Tags are only ever added, so tags an admin removed by hand on a tagged message stay
removed.

Only patch history is tagged (patches, hotfixes and change notices): a topic says what a change was about, and
context (news, press releases and developer posts) states no change. Context messages tagged before this rule
keep their tags.
"""
import re

PATCH_TAGS = [
    ('bug-fixes',     'Bug Fixes'),
    ('new-content',   'New Content'),
    ('class-changes', 'Class Changes'),
    ('spells',        'Spells'),
    ('items',         'Items'),
    ('zones',         'Zones'),
    ('tradeskills',   'Tradeskills'),
    ('pvp',           'PvP'),
    ('ui',            'UI'),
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


def current_topic_slug(slug: str) -> str:
    """A topic's slug now: the new one for a slug renamed in 0079, else slug as given."""
    return RENAMED_TOPICS.get(slug, slug)


TAG_PATTERNS = {
    'bug-fixes':     re.compile(r'\b(bug|fix|fixed|correct|corrected|crash)\b', re.IGNORECASE),
    'new-content':   re.compile(r'\b(new zone|new spell|new item|new quest|new npc|new area)\b', re.IGNORECASE),
    'class-changes': re.compile(r'\b(warrior|monk|paladin|shadow knight|druid|cleric|shaman|bard|rogue|wizard|magician|enchanter|necromancer|ranger|beastlord|berserker)\b', re.IGNORECASE),
    'spells':        re.compile(r'\b(spell|resist|mana)\b', re.IGNORECASE),
    'items':         re.compile(r'\b(item|loot|weapon|armor|container)\b', re.IGNORECASE),
    'zones':         re.compile(r'\b(zone|dungeon|instance)\b', re.IGNORECASE),
    'tradeskills':   re.compile(r'\b(tradeskill|smithing|tailoring|pottery|brewing|fletching|baking|jewelry|research)\b', re.IGNORECASE),
    'pvp':           re.compile(r'\b(pvp|player vs player)\b', re.IGNORECASE),
    'ui':            re.compile(r'\b(interface|ui|hotkey|chat command)\b', re.IGNORECASE),
    'server-infrastructure': re.compile(r'\b(server|downtime|maintenance|restart)\b', re.IGNORECASE),
}


def tag_slugs_for(text: str) -> list[str]:
    """The slugs of the tags whose words appear in text."""
    return [slug for slug, pattern in TAG_PATTERNS.items() if pattern.search(text or '')]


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


def tag_keywords() -> dict[str, list[str]]:
    """
    The words each tag looks for, read from TAG_PATTERNS so the topics page always shows the rules in use.

    Each pattern is a list of alternatives between word boundaries; an alternative ending in "?" makes its
    last letter optional ("fixed?" is "fixe" or "fixed").
    """
    keywords = {}
    for slug, pattern in TAG_PATTERNS.items():
        inner = pattern.pattern.removeprefix(r'\b(').removesuffix(r')\b')
        words = []
        for alternative in inner.split('|'):
            if alternative.endswith('?'):
                words += [alternative[:-2], alternative[:-1]]
            else:
                words.append(alternative)
        keywords[slug] = words
    return keywords
