import re

from django.db import migrations

# The import that first filled the live site read an older combined file of the patch archive, which
# marked where each half-year file began. The message before each boundary kept the boundary in its
# text: the dotted end rule, a "--- FROM FILE: patches-2006-2.txt ---" marker, the next file's heading
# and the rule that opens the next message's header box. Most messages end with an end rule and that
# opening rule. Migration 0007 handled the tails left by a different import, so it missed these.
JUNK_LINE = (
    r'(?:-{10,}|\.{10,}|--- FROM FILE: [^\n]*---'
    r'|Patch Messages from [A-Z][a-z]+ \d{4} to [A-Z][a-z]+ \d{4})'
)
JUNK_TAIL_RE = re.compile(r'(?:\s*\n[ \t]*' + JUNK_LINE + r'[ \t\r]*)+\s*\Z')


def stripped(text):
    return JUNK_TAIL_RE.sub('', text)


def strip_old_import_tails(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    messages = PatchMessage.objects.using(schema_editor.connection.alias)
    for message in messages.only('body_plaintext', 'body_markdown'):
        changed = []
        for field in ('body_plaintext', 'body_markdown'):
            text = getattr(message, field)
            if text and stripped(text) != text:
                setattr(message, field, stripped(text))
                changed.append(field)
        if changed:
            message.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0008_patchmessage_expansions_through_terror_of_luclin'),
    ]

    operations = [
        migrations.RunPython(strip_old_import_tails, migrations.RunPython.noop),
    ]
