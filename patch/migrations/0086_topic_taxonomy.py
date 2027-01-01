"""
Four new topics, from the patch notes' own section headings, and New Content retired.

From the mid-2000s the patch notes group their changes under headings such as "*** AA ***", "*** NPCs ***",
"*** Quests & Events ***" and "*** Progression Servers ***", and none of these subjects had a topic: AAs reached
Spells only when a line also said spell or mana, NPC changes reached Zones only when a line also said zone, quests
had only New Content, and progression server rules reached Server Infrastructure only through the word "server".
This adds the four topics, found from words as every topic is (patch/tagging.py), to patch history only:

- Alternate Advancement: aa, aas, alternate advancement, alternate ability, alternate abilities
- NPCs: npc, npcs
- Quests & Events: quest(s), task(s), mission(s), live/holiday/anniversary event(s); "task bar" doesn't count
- Progression Servers: progression server(s), time-locked progression (with or without the hyphen)

Every short message (under 250 words) these words match was read, with 30 of the longer ones for each topic and
every longer one with a single matching line for NPCs and Quests & Events (dev copy, 2027-01-01). The words
matched their subject with a few exceptions, listed in EXCLUDED with what the text says: messages whose only
match names an NPC as the target or reference of a change to something else (a window, a chat filter, a spell, a
pet, a crash), and four whose only "task" or "quest" isn't one. Three messages whose section heading names the
subject but whose lines don't use the words are added by hand (HAND_ADDED), each with its heading.

New Content ("new zone", "new spell", "new item", "new quest", "new npc", "new area") is retired: reading its 56
patch messages, about half announce new content and half match a phrase in passing ("a new spell effect", "when
starting a new quest"), and it missed most new content ("two new zones per day"). Every one of its messages keeps
other topics (dev copy). Its tag is deleted; its address moves to the topics page (patch.tagging.RETIRED_TOPICS).

Only the four new topics are added: the other topics' words are not run again, so no other tag changes. Undoing
this deletes the four topics and gives New Content back to the messages listed in NEW_CONTENT_MESSAGES.
"""
import re

from django.db import migrations, transaction

PATCH_HISTORY_TYPES = ('patch', 'hotfix', 'change_notice')


def _words(*words):
    return re.compile(r'\b(' + '|'.join(words) + r')\b', re.IGNORECASE)


# slug: (name, words), frozen copies of patch/tagging.py's
TOPICS = {
    'alternate-advancement': ('Alternate Advancement', _words(
        'aa', 'aas', 'alternate advancement', 'alternate ability', 'alternate abilities')),
    'npcs': ('NPCs', _words('npc', 'npcs')),
    'quests-and-events': ('Quests & Events', _words(
        'quest', 'quests', 'task', 'tasks', 'mission', 'missions', 'live event', 'live events', 'holiday event',
        'holiday events', 'anniversary event', 'anniversary events')),
    'progression-servers': ('Progression Servers', _words(
        'progression server', 'progression servers', 'time-locked progression', 'time locked progression')),
}
EXCEPTIONS = {
    'quests-and-events': _words('task bar', 'task bars'),
}

# topic: {message: what its only matching words say}. Read on the dev copy; the words match, the subject doesn't.
EXCLUDED = {
    'npcs': {
        '1998-07-07-2': 'keyboard keys: "N" = Target nearest NPC',
        '1998-09-01-1': 'rules of conduct: areas "where NPCs can\'t or won\'t go"',
        '1999-04-06-1': 'a client crash: "Crashing while giving newbie items to NPCs."',
        '1999-04-12-1': 'players\' corpses: "should now appear at the feet of the NPC that dealt the deathblow"',
        '1999-05-25-1': 'a caster crash: "After casting a spell at an NPC, if the target were lost ..."',
        '1999-08-26-1': 'PvP damage: "60 percent that of player vs NPC damage"',
        '1999-09-14-1': 'no change: "The damage done to an NPC remains unchanged."',
        '1999-10-13-1': 'chat: the language is noted "When receiving a text message from either an NPC or PC"',
        '2000-08-16-2': 'the "U" key: "consider NPCs, and use bankers, merchants"',
        '2001-03-27-1': 'a chat filter option: "NPC spells and Bard songs (all options)"',
        '2001-03-27-3': 'a chat filter option: server-side filtering of "NPC spells"',
        '2001-03-28-1': 'containers: "as instructed by in game instructions or npc\'s"',
        '2001-05-30-1': 'a chat variable: %r returns "NPC" for targeted NPCs',
        '2001-05-31-1': 'no change: "PvE (combat versus NPCs) remains unaffected."',
        '2002-07-31-1': 'a setting: "NPC and PC names display settings should be saved"',
        '2004-08-11-1': 'pets: "Pets will no longer attacks NPCs after their owner has COH\'d"',
        '2005-05-11-1': 'names: "Names above players/NPCs should now be visible at twice the distance"',
        '2008-09-30-1': 'a spell: "can now only be cast on NPCs to address a stability issue"',
        '2008-10-07-1': 'the target window, /target and /hidecorpse npc',
        '2009-08-19-1': 'a window: "The NPC Journal now defaults to \'disabled\'"',
        '2016-04-22-2': 'quest credit: "would not count NPCs towards the kill total for this quest"',
        '2017-11-15-1': 'spell names: "cast by other players and NPCs regardless of your level difference"',
        '2019-11-20-1': 'zone stability: "related to buffs / debuffs on NPCs"',
        '2021-07-26-1': 'chat messages: "All NPCs should display heal over time messages now"',
        '2025-05-21-1': 'melee range: "the target ring radius of the NPC"',
        '2025-12-02-1': 'a crash: "when giving keyring items to an NPC"',
        '2026-09-16-1': 'a discipline\'s procs: changed "to NPC only"',
    },
    'quests-and-events': {
        '2001-02-21-1': 'not a task: "much too easy a task for the tank"',
        '2001-03-28-1': 'containers: "trade skill components or quest components in any combine button container"',
        '2004-06-30-1': 'the Guide Program\'s recruiting: "dynamic content such as quests, events"',
        '2006-02-23-1': 'a tradeskill: "The pottery task now makes the combine check"',
    },
}

# topic: {message: (its heading, a line of the text under it)}. The heading names the subject; its lines don't use
# the words. The line is checked to be in the text before the topic is added.
HAND_ADDED = {
    'progression-servers': {
        # *** Progression *** : Coirnav is the progression server launched March 16, 2018 (2018-03-14-1)
        '2018-03-15-1': ('*** Progression ***', '- Calendar events for Coirnav will display correctly.'),
        '2018-03-19-1': ('*** Progression ***', '- Calendar events for Coirnav will display correctly.'),
    },
    'quests-and-events': {
        # ** Events ** : an encounter, as the later "Quests & Events" heading groups them
        '2003-08-07-1': ('** Events **', '- Caverns of Exile - An event NPC who was doing too much damage has'),
    },
}

# The messages with New Content before this, to give it back on undoing (dev copy: 56 patch history, 1 context)
NEW_CONTENT = ('new-content', 'New Content')
NEW_CONTENT_MESSAGES = [
    '2008-06-11-1',  # has it on production ("new item icons" meets the old word "new item"); dev lacked it
    '1999-02-15-1', '1999-05-25-1', '1999-10-13-1', '2000-01-28-1', '2000-05-12-1', '2001-01-17-1', '2001-02-21-1',
    '2001-12-04-1', '2002-03-19-1', '2002-05-09-1', '2002-07-24-1', '2002-09-26-1', '2002-10-21-1', '2002-11-15-1',
    '2002-11-19-1', '2002-11-22-1', '2003-06-11-1', '2003-07-10-1', '2003-09-09-1', '2003-12-18-1', '2004-01-22-1',
    '2004-05-27-1', '2004-09-14-1', '2004-10-13-1', '2004-12-15-1', '2005-04-12-1', '2005-05-11-1', '2005-06-29-1',
    '2005-09-13-1', '2005-10-27-1', '2007-02-13-1', '2007-04-18-1', '2007-05-16-1', '2007-11-13-1', '2008-04-17-1',
    '2008-12-09-1', '2010-05-12-1', '2011-01-13-1', '2011-02-09-1', '2013-10-10-1', '2014-03-12-1', '2014-05-21-1',
    '2014-07-16-1', '2015-02-25-1', '2015-07-22-1', '2015-11-18-1', '2016-11-16-1', '2017-04-19-1', '2018-10-24-1',
    '2020-02-11-1', '2020-08-19-1', '2021-11-17-1', '2022-04-20-1', '2024-02-21-1', '2024-08-21-1', '2025-02-12-1',
    '2025-11-12-1',
]


def matches(slug, text):
    """Whether a new topic's words are in text, as patch/tagging.py reads them."""
    exception = EXCEPTIONS.get(slug)
    if exception:
        text = exception.sub(' ', text)
    return bool(TOPICS[slug][1].search(text))


def check_starting_state(PatchMessage, PatchTag):
    """Stop unless New Content is on exactly the frozen messages and no new topic exists yet, so that undoing this
    restores the database it ran on (the lists were made from the dev copy)."""
    have = set(PatchMessage.objects.filter(tags__slug=NEW_CONTENT[0]).values_list('slug', flat=True))
    problems = [f'New Content is also on {s}' for s in sorted(have - set(NEW_CONTENT_MESSAGES))]
    problems += [f'New Content is not on {s}' for s in sorted(set(NEW_CONTENT_MESSAGES) - have)]
    problems += [f'The topic {s} already exists' for s in PatchTag.objects.filter(slug__in=TOPICS)
                 .values_list('slug', flat=True)]
    if problems:
        raise RuntimeError('This database differs from the one the frozen lists were made from; nothing was '
                           'changed:\n  ' + '\n  '.join(problems))


def add_topics(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchTag = apps.get_model('patch', 'PatchTag')
    check_starting_state(PatchMessage, PatchTag)
    with transaction.atomic():
        tags = {slug: PatchTag.objects.get_or_create(slug=slug, defaults={'name': name})[0]
                for slug, (name, _) in TOPICS.items()}
        for message in PatchMessage.objects.filter(patch_type__in=PATCH_HISTORY_TYPES).only('id', 'slug',
                                                                                              'body_plaintext'):
            text = message.body_plaintext or ''
            found = [slug for slug in TOPICS if matches(slug, text) and message.slug not in EXCLUDED.get(slug, {})]
            found += [slug for slug, added in HAND_ADDED.items()
                      if message.slug in added and added[message.slug][1] in text and slug not in found]
            if found:
                message.tags.add(*(tags[slug] for slug in found))
        PatchTag.objects.filter(slug=NEW_CONTENT[0]).delete()  # its links go with it


def restore(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchTag = apps.get_model('patch', 'PatchTag')
    with transaction.atomic():
        PatchTag.objects.filter(slug__in=TOPICS).delete()
        tag, _ = PatchTag.objects.get_or_create(slug=NEW_CONTENT[0], defaults={'name': NEW_CONTENT[1]})
        for message in PatchMessage.objects.filter(slug__in=NEW_CONTENT_MESSAGES):
            message.tags.add(tag)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0085_add_six_known_missing_messages'),
    ]

    operations = [
        migrations.RunPython(add_topics, restore),
    ]
