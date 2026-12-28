from datetime import datetime, timezone

from django.db import migrations

# "1998 12 31" was stored as December 13, 1998, its day and month digits swapped. The beta patch notes
# (Project 1999 wiki, from the Japanese site that kept them) file the message under December 31, 1998.
TITLE = '1998 12 31'
STORED = datetime(1998, 12, 13, tzinfo=timezone.utc)
CORRECT = datetime(1998, 12, 31, tzinfo=timezone.utc)


def correct_date(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.using(schema_editor.connection.alias).filter(
        title=TITLE, patch_date=STORED,
    ).update(patch_date=CORRECT, patch_year=CORRECT.year)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0011_old_import_times_as_written'),
    ]

    operations = [
        migrations.RunPython(correct_date, migrations.RunPython.noop),
    ]
