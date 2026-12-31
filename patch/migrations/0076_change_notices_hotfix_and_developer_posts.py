"""
Give 19 of the messages typed news their own type, by the rule for the two collections: a change notice is an
official statement that a change to the game or client was made, or goes live on a stated date, whoever posted it,
outside a patch message; promises or plans ("will change next patch") are context; a developer post is developer
commentary (forum post, Q&A, letter) that doesn't itself state a change.

- 13 change notices, which join patch history. Each states a change that was made (1999-10-21-1: "two changes
  that went up yesterday which we forgot to mention"), or one going live on a stated day (1999-07-29-1: the Plane
  of Fear's NPCs, "tomorrow morning at 10:00am Pacific"; 1999-08-02-1: the servers come down "early today" to fix
  a bug Saturday's patch brought in).
- 1 hotfix: 2006-03-15-2, headed "EverQuest Live Update - 03/15/06", one line on what was addressed.
- 5 developer posts, which stay context: Geoffrey Zatkin's notes on enchanter spells (1999-05-21-1), the March 14,
  2000 notice of a producer's letter (2000-03-14-1), a developer's answers on enchanter illusions (2000-08-31-1),
  the January 14, 2001 producer's letter on experience (2001-01-14-1) and the September 18, 2001 melee changes on
  the Test Server, posted to ask for feedback (2001-09-18-1). None states a change made to the live game: they
  give plans, reasons or changes on the Test Server, or point to a letter.

The other messages typed news or press release stay as they are, among them six that were considered for change
notices and are left as news for now: 1999-08-04-1 (says the servers are being updated, not what changed),
1999-08-10-1 (a change that won't be made), 2005-12-15-1 (an explanation of the week's downtime, with one line on a
fix), 2006-01-18-2 (character rollbacks to come), 2006-06-08-1 (DirectX 9.0c "with the update coming up next
week") and 2007-12-17-1 (a bug a fix is hoped for).

A message is changed only if it is still on the site at that address, still has the type it has now, and its text
is still the text read now (by a fingerprint of its letters and digits). A message that would change collection is
also left alone if it is another version of a message or has other versions (versions are in the same collection),
and one that would move into context if an item's, NPC's, spell's, zone's or quest's history names it (those name
patch history only). Its updated_at is set, as its page changes. Undoing this gives each message changed back its
type, on the same conditions.
"""
import hashlib
import re

from django.db import migrations
from django.utils import timezone

PATCH_HISTORY_TYPES = ('patch', 'hotfix', 'change_notice')

# (slug, type now, fingerprint of its text now, its new type)
MOVES = [
    ('1999-07-29-1', 'news', 'c1f4008120ba', 'change_notice'),
    ('1999-08-02-1', 'news', '86a5846f8fbb', 'change_notice'),
    ('1999-09-15-1', 'news', '23c31ee190d4', 'change_notice'),
    ('1999-10-21-1', 'news', '876739378a18', 'change_notice'),
    ('1999-11-16-1', 'news', '89107ee19e48', 'change_notice'),
    ('1999-12-09-1', 'news', '42ec4cda78a1', 'change_notice'),
    ('1999-12-15-1', 'news', '878f6d2c5eb1', 'change_notice'),
    ('2000-02-17-2', 'news', 'b95ce5cb16c6', 'change_notice'),
    ('2000-02-17-3', 'news', '4e7ce28c8301', 'change_notice'),
    ('2000-08-24-1', 'news', '014e56ce29a8', 'change_notice'),
    ('2001-03-27-2', 'news', 'f49859c7f320', 'change_notice'),
    ('2001-03-28-1', 'news', '4ec89df897c6', 'change_notice'),
    ('2023-03-20-1', 'news', '5d5b81a17031', 'change_notice'),
    ('2006-03-15-2', 'news', '5ba44e4b3071', 'hotfix'),
    ('1999-05-21-1', 'news', '80b31298225c', 'developer_post'),
    ('2000-03-14-1', 'news', '25786aecfebf', 'developer_post'),
    ('2000-08-31-1', 'news', '676f0e0d287e', 'developer_post'),
    ('2001-01-14-1', 'news', 'f86b41e11d38', 'developer_post'),
    ('2001-09-18-1', 'news', 'e986d4e727d7', 'developer_post'),
]

# What links a message to patch history, as (app, model, field to the message)
HISTORY_MODELS = [('items', 'ItemPatchHistory'), ('npcs', 'NPCPatchHistory'), ('spells', 'SpellPatchHistory'),
                  ('zones', 'ZonePatchHistory'), ('quests', 'QuestPatchHistory')]


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def is_patch_history(patch_type):
    return patch_type in PATCH_HISTORY_TYPES


def has_versions(apps, message):
    """Whether the message is another version of one, or has other versions: they are in the same collection."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    return bool(message.variant_of_id) or PatchMessage.objects.filter(variant_of=message).exists()


def has_history(apps, message):
    """Whether an item's, NPC's, spell's, zone's or quest's history names the message: those are patch history."""
    return any(apps.get_model(app, model).objects.filter(patch=message).exists() for app, model in HISTORY_MODELS)


def move(apps, moves):
    """Each (slug, from type, fingerprint, to type): change the message if it is as expected. Returns the slugs."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    changed = []
    for slug, old_type, text, new_type in moves:
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or message.patch_type != old_type or fingerprint(message.body_plaintext) != text:
            continue
        if is_patch_history(old_type) != is_patch_history(new_type) and (
                has_versions(apps, message) or (not is_patch_history(new_type) and has_history(apps, message))):
            continue  # another collection: its versions would be in the other, or its history links in context
        # update(), so only the type and updated_at change (a historical model's save() would write every field)
        PatchMessage.objects.filter(pk=message.pk).update(patch_type=new_type, updated_at=timezone.now())
        changed.append(slug)
    return changed


def forwards(apps, schema_editor):
    move(apps, MOVES)


def backwards(apps, schema_editor):
    move(apps, [(slug, new_type, text, old_type) for slug, old_type, text, new_type in MOVES])


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0075_collections_and_timestamps'),
        ('items', '0007_patch_history_only'),
        ('npcs', '0004_patch_history_only'),
        ('spells', '0004_patch_history_only'),
        ('zones', '0004_patch_history_only'),
        ('quests', '0012_patch_history_only'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
