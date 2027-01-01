"""
Move four NPC pages to the TAKP NPCs their own text describes.

The pages were attached to NPC IDs from this site's earlier game database (a fork of Project Quarm's). Since the
game database was loaded from TAKP's release of 2026-11-18, those IDs don't exist, so the pages couldn't be reached.
Each page's text names its dragon, and TAKP has each one under another ID:

  119036 -> 119112 Wuoshi              "This lady dragon guards the Dragon Portal in the Wakening Lands."
  124134 -> 124002 #Dozekar_the_Cursed "Dozekar is cursed to be resurrected only to be slain repeatedly..."
                                       (on the earlier database 124134 was #Eashen_of_the_Sky, so this page was
                                       already attached to the wrong NPC)
  124167 -> 124010 #Aaryonar           "Aaryonar guards the entrance to the main ring of the northern wing..."
  124181 -> 124074 #Lord_Kreizenn      "Casts ... Wave of Flame ... Lord Kreizenn is one of the ..."

Only the page's NPC ID changes; its text is untouched. A page moves only if its text starts as quoted (or, for
Kreizenn, names him) and the new ID has no page yet; otherwise it is left alone. Other servers using this code,
which don't have these pages, are unaffected.
"""
from django.db import migrations

MOVES = [
    (119036, 119112, lambda text: text.startswith('This lady dragon guards the Dragon Portal in the Wakening Lands')),
    (124134, 124002, lambda text: text.startswith('Dozekar is cursed to be resurrected')),
    (124167, 124010, lambda text: text.startswith('Aaryonar guards the entrance to the main ring')),
    (124181, 124074, lambda text: 'Lord Kreizenn' in text and 'Wave of Flame' in text),
]


def move(apps, pairs):
    NpcPage = apps.get_model('npcs', 'NpcPage')
    for old, new, is_it in pairs:
        page = NpcPage.objects.filter(npc_id=old).first()
        if page and is_it(page.description) and not NpcPage.objects.filter(npc_id=new).exists():
            NpcPage.objects.filter(npc_id=old).update(npc_id=new)


def forwards(apps, schema_editor):
    move(apps, MOVES)


def backwards(apps, schema_editor):
    move(apps, [(new, old, is_it) for old, new, is_it in MOVES])


class Migration(migrations.Migration):
    dependencies = [
        ('npcs', '0004_patch_history_only'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
