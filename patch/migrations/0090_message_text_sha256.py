"""
Each message's published checksum: text_sha256, the SHA-256 of its header and text in the canonical form
patch/text_hash.py defines and the message pages publish. Filled here for every message from its stored text,
which is read and never changed. Undoing the migration drops the column; applying it again fills it again, with
the same values, as they come from the text alone.

From here on PatchMessage.save() keeps it in step, and a data migration that adds messages or changes their text
calls mark_text_corrected() or refresh_text_sha256() (patch.models), which set it.
"""
from django.db import migrations, models

from patch.text_hash import message_sha256


def fill(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for pk, header, body in PatchMessage.objects.values_list('pk', 'header', 'body_plaintext').iterator():
        PatchMessage.objects.filter(pk=pk).update(text_sha256=message_sha256(header, body))


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0089_eq_magic_source_profile'),
    ]

    operations = [
        migrations.AddField(
            model_name='patchmessage',
            name='text_sha256',
            field=models.CharField(
                blank=True, db_index=True, default='', editable=False, max_length=64,
                help_text="SHA-256 of the message's header and text in the canonical form published on its page "
                          "(patch/text_hash.py). Changes only when the text does; check_message_hashes checks it."),
        ),
        # Nothing to undo in the data: removing the column (the step above, undone) removes the values
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
