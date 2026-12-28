"""
Clear the note "Combined EverQuest live server patch archive, 1999–2010" from messages with a recorded source.

Migration 0004 gave that note to every message on the site at the time, including the 1998 beta messages, which
aren't in that file. Where 0022 or 0024 has since recorded where a message's text came from, the note is removed.
Messages with no recorded source keep it.
"""
from django.db import migrations

OLD_IMPORT = 'Combined EverQuest live server patch archive, 1999–2010'


def clear(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.filter(source_notes=OLD_IMPORT).exclude(source_name='').update(source_notes='')


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0024_correct_sources_and_list_all_missing_messages'),
    ]

    operations = [
        migrations.RunPython(clear, migrations.RunPython.noop),
    ]
