import re
from datetime import timedelta

from django.db import migrations, transaction

# The import that first filled the live site read each message's time as written (US Pacific, as the
# messages say) but stored it five hours later, as if it were UTC-5. An evening message therefore landed
# on the next day: "1999 04 12" (7:00pm) was shown as April 13. Later imports store the date and time as
# written, so these rows are moved back to that convention. A row is only moved when its stored time is
# five hours after the time in its own header line, or is 05:00 for a header without a time (midnight
# plus five hours). Rows already at midnight, and any row that doesn't fit, are left alone.
OLD_IMPORT = 'Combined EverQuest live server patch archive, 1999–2010'
OFFSET = timedelta(hours=5)
TIME_RE = re.compile(r'\b(\d{1,2})(?::(\d\d))?\s*([ap])\.?\s*m\b|\b(noon|midnight)\b', re.IGNORECASE)


def header_time(body):
    """(hour, minute) written in the message's first lines, or None."""
    lines = [line for line in (body or '').replace('\r', '').split('\n')[:4]
             if line.strip() and not set(line.strip()) <= set('-')]
    m = TIME_RE.search('\n'.join(lines))
    if not m:
        return None
    if m.group(4):
        return (12 if m.group(4).lower() == 'noon' else 0), 0
    return int(m.group(1)) % 12 + (12 if m.group(3).lower() == 'p' else 0), int(m.group(2) or 0)


def stored_late(patch_date, body):
    """Whether the stored time is five hours after the time as written."""
    written = header_time(body)
    as_written = patch_date - OFFSET
    if written is None:
        return (patch_date.hour, patch_date.minute, patch_date.second) == (5, 0, 0)
    return (as_written.hour, as_written.minute) == written or (patch_date.hour, patch_date.minute) == (5, 0)


def move_to_time_as_written(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    messages = PatchMessage.objects.using(schema_editor.connection.alias)
    with transaction.atomic(using=schema_editor.connection.alias):
        for message in messages.filter(source_notes=OLD_IMPORT).only('patch_date', 'body_plaintext'):
            if stored_late(message.patch_date, message.body_plaintext):
                messages.filter(pk=message.pk).update(patch_date=message.patch_date - OFFSET)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0010_claws_of_veeshan_launch_date'),
    ]

    operations = [
        migrations.RunPython(move_to_time_as_written, migrations.RunPython.noop),
    ]
