# body_markdown was a second, formatted copy of each message's text. Since the Formatted tab was removed the site
# doesn't show, edit, import or export it, and the checksum covers the header and body_plaintext only. Back up the
# two columns before applying: undoing this migration brings the columns back empty, not their contents.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0091_source_artifacts'),
    ]

    operations = [
        migrations.RemoveField(model_name='patchmessage', name='body_markdown'),
        migrations.RemoveField(model_name='patchmessage', name='markdown_edited'),
    ]
