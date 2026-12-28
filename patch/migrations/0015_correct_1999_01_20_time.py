from datetime import datetime, timezone

from django.db import migrations

# "1999 01 20 1" was stored at 7:30pm, but its header and the Phase 4 beta CD's eqnews.txt both say
# "1/20/99 2:30am". Migration 0011 left it alone because its stored time didn't fit the first import's
# five-hour offset.
TITLE = '1999 01 20 1'
STORED = datetime(1999, 1, 20, 19, 30, tzinfo=timezone.utc)
AS_WRITTEN = datetime(1999, 1, 20, 2, 30, tzinfo=timezone.utc)


def correct_time(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.using(schema_editor.connection.alias).filter(
        title=TITLE, patch_date=STORED,
    ).update(patch_date=AS_WRITTEN)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0014_redate_smedley_letter_to_1999_04_29'),
    ]

    operations = [
        migrations.RunPython(correct_time, migrations.RunPython.noop),
    ]
