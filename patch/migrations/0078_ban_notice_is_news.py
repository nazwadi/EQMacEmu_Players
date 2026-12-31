"""
Type the October 29, 1999 ban notice (1999-10-29-1) as news, so it moves from patch history to context.

Its text says several people were banned for using "Hack" programs and that cheaters will be banned on the first
offense. That is enforcement, not a change to the game or client, so by the rule for the two collections it is
context. Nothing ties it to a patch: the archive has no patch message on October 29, 1999 (the ones either side are
October 28, 7:00am, and November 1), and the text mentions none. Its only copy is the combined live patch archive it
was imported from, quoted in a Usenet reply the same day. The Project 1999 wiki goes from October 28 to November 1
without it, and it isn't in the TAKP wiki, eqtrade.com (whose archive ends October 18, 1999) or the other archives
checked.

The guards are migration 0076's: the message changes only if it is still at that address with its current type and
text (by fingerprint), has no other versions, and isn't named in an item's, NPC's, spell's, zone's or quest's
history. Only its type and updated_at change; its header and text don't. Undoing this types it a patch again, on the
same conditions.
"""
import importlib

from django.db import migrations

reclassify = importlib.import_module('patch.migrations.0076_change_notices_hotfix_and_developer_posts')

# (slug, type now, fingerprint of its text now, its new type)
MOVES = [
    ('1999-10-29-1', 'patch', '4254298e4e0b', 'news'),
]


def forwards(apps, schema_editor):
    reclassify.move(apps, MOVES)


def backwards(apps, schema_editor):
    reclassify.move(apps, [(slug, new_type, text, old_type) for slug, old_type, text, new_type in MOVES])


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0077_titles_for_five_developer_posts'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
