"""
The plural words of five topics, which matched nothing before: a topic's words are whole words, so "zones",
"spells", "items", "tradeskills", "fixes", "bugs" and "crashes" never counted, and messages such as "we will be
adding two new zones per day" (1998-09-15-1) or the section headings "*** Spells ***" and "*** Tradeskills ***"
got no topic from them. patch/tagging.py now has these words:

- Bug Fixes: fixes, bugs, crashes
- Zones: zones, dungeons, instances
- Spells: spells, resists
- Items: items, weapons, containers
- Tradeskills: tradeskills

This adds a topic only to the patch history messages whose text has one of its new words and none of its old
ones, and that don't have the topic yet, so a topic an admin removed from a message its old words matched stays
removed. Every short message (under 250 words) this adds a topic to was read, with 30 of the longer ones for each
topic, and every one was checked for the words used in another sense (dev copy, 2027-01-01). Those that use a
new word in another sense are listed in EXCLUDED with what the text says ("in certain instances", "menu items").
No other tag changes.

Undoing this takes the topic from the same messages, except the ones in ALREADY_TAGGED: they had the topic before
this (tags stored from an earlier copy of their text), so they keep it.
"""
import re

from django.db import migrations, transaction

PATCH_HISTORY_TYPES = ('patch', 'hotfix', 'change_notice')


def _words(*words):
    return re.compile(r'\b(' + '|'.join(words) + r')\b', re.IGNORECASE)


# topic: (its words before this, its words added), frozen copies of patch/tagging.py's
WORDS = {
    'bug-fixes': (('bug', 'fix', 'fixed', 'correct', 'corrected', 'crash'), ('fixes', 'bugs', 'crashes')),
    'spells': (('spell', 'resist', 'mana'), ('spells', 'resists')),
    'items': (('item', 'loot', 'weapon', 'armor', 'container'), ('items', 'weapons', 'containers')),
    'zones': (('zone', 'dungeon', 'instance'), ('zones', 'dungeons', 'instances')),
    'tradeskills': (('tradeskill', 'smithing', 'tailoring', 'pottery', 'brewing', 'fletching', 'baking', 'jewelry',
                     'research'), ('tradeskills',)),
}
OLD = {slug: _words(*old) for slug, (old, _) in WORDS.items()}
ADDED = {slug: _words(*added) for slug, (_, added) in WORDS.items()}
NOW = {slug: _words(*old, *added) for slug, (old, added) in WORDS.items()}  # the words patch/tagging.py has now

# topic: {message: what its only new word says}. Read on the dev copy; the word is there in another sense.
EXCLUDED = {
    'bug-fixes': {
        '1999-02-10-1': 'not a fix: "Bugs and issues will arise." (the Phase 4 beta welcome)',
    },
    'zones': {
        '2003-08-19-1': 'the expansion\'s name: "Lost Dungeons of Norrath Downloads"',
        '2004-03-25-1': 'cases: "There are instances where you will see no change"',
        '2011-09-21-1': 'cases: "unnecessary warnings in certain instances"',
        '2025-10-15-1': 'occurrences: "Changed all instances of Druzzil Ro to a new model"',
        '2026-06-01-1': 'cases: "Corrected some instances where merchants were available"',
        '2026-06-17-1': 'cases: "Corrected some instances where merchants were available"',
    },
    'items': {
        '1999-07-07-1': 'points of a notice: "Please be aware that these items may change at any time."',
        '2006-01-18-1': 'a menu: "a couple new menu items under the character menu"',
    },
}

# topic: messages that had the topic before this though only its new words are in their text (dev copy)
ALREADY_TAGGED = {
    'bug-fixes': ['1999-02-16-1'],
    'zones': ['2002-05-09-1', '2002-11-15-1', '2002-11-22-1'],
    'spells': ['2002-06-05-1'],
    'items': ['2002-05-09-1', '2002-12-12-1'],
}


def only_new_words(slug, text):
    """Whether text has a topic's new words and none of its old ones."""
    return bool(ADDED[slug].search(text)) and not OLD[slug].search(text)


def _messages(apps):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    return PatchMessage.objects.filter(patch_type__in=PATCH_HISTORY_TYPES).only('id', 'slug', 'body_plaintext')


def check_starting_state(apps, tags):
    """Stop unless the messages that already have a topic through its new words alone are exactly ALREADY_TAGGED,
    so that undoing this removes only what it added (the lists were made from the dev copy)."""
    problems = []
    for message in _messages(apps).prefetch_related('tags'):
        has = {tag.slug for tag in message.tags.all()}
        for slug in tags:
            if slug in has and only_new_words(slug, message.body_plaintext or '') \
                    and message.slug not in EXCLUDED.get(slug, {}) \
                    and message.slug not in ALREADY_TAGGED.get(slug, []):
                problems.append(f'{message.slug} already has {slug}')
    if problems:
        raise RuntimeError('This database differs from the one the frozen lists were made from; nothing was '
                           'changed:\n  ' + '\n  '.join(problems))


def add(apps, schema_editor):
    PatchTag = apps.get_model('patch', 'PatchTag')
    with transaction.atomic():
        tags = {tag.slug: tag for tag in PatchTag.objects.filter(slug__in=WORDS)}
        check_starting_state(apps, tags)
        for message in _messages(apps).prefetch_related('tags'):
            has = {tag.slug for tag in message.tags.all()}
            text = message.body_plaintext or ''
            found = [slug for slug in tags if slug not in has and only_new_words(slug, text)
                     and message.slug not in EXCLUDED.get(slug, {})]
            if found:
                message.tags.add(*(tags[slug] for slug in found))


def remove(apps, schema_editor):
    PatchTag = apps.get_model('patch', 'PatchTag')
    with transaction.atomic():
        tags = {tag.slug: tag for tag in PatchTag.objects.filter(slug__in=WORDS)}
        for message in _messages(apps):
            text = message.body_plaintext or ''
            found = [slug for slug in tags if only_new_words(slug, text)
                     and message.slug not in EXCLUDED.get(slug, {})
                     and message.slug not in ALREADY_TAGGED.get(slug, [])]
            if found:
                message.tags.remove(*(tags[slug] for slug in found))


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0086_topic_taxonomy'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
