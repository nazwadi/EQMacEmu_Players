from datetime import datetime, timezone

from django.db import migrations

# Claws of Veeshan launched on December 8, 2020 (its launch notes that day say "Claws of Veeshan is now
# available"), but the importer used December 15, so the messages of its first week were filed under
# Torment of Velious.
LAUNCH = datetime(2020, 12, 8, tzinfo=timezone.utc)
FORMERLY_USED = datetime(2020, 12, 15, tzinfo=timezone.utc)


def file_under_claws_of_veeshan(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.using(schema_editor.connection.alias).filter(
        patch_date__gte=LAUNCH, patch_date__lt=FORMERLY_USED, expansion='tov',
    ).update(expansion='cov')


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0009_strip_old_import_tails'),
    ]

    operations = [
        migrations.RunPython(file_under_claws_of_veeshan, migrations.RunPython.noop),
    ]
