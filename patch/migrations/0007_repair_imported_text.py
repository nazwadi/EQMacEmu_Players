import re

from django.db import migrations

# Two kinds of damage from the first import, which read one combined file of the patch archive:
#
# 1. Characters U+0080–U+009F are control codes nobody types. In patch messages they are Windows-1252
#    punctuation (curly quotes, dashes, ™, …) that the import read as Latin-1, so a message says
#    "today\x92s" where the archive says "today’s". Migration 0005 repaired the UTF-8 messages only.
# 2. The combined file joined the half-year files without line breaks, so the last message of each
#    half year ends with the archive's dotted end rule and/or the next file's heading, sometimes run
#    into its last line ("- The EverQuest TeamPatch Messages from January 2008 to June 2008").
C1_RE = re.compile('[\x80-\x9f]')
NEXT_FILE_HEADING_RE = re.compile(r'Patch Messages from [A-Z][a-z]+ \d{4} to [A-Z][a-z]+ \d{4}\s*\Z')
END_RULE_TAIL_RE = re.compile(r'\s*\n[ \t]*\.{10,}[ \t]*\Z')


def as_cp1252(match):
    try:
        return bytes([ord(match.group())]).decode('cp1252')
    except UnicodeDecodeError:  # one of the five bytes Windows-1252 leaves undefined: keep it
        return match.group()


def repaired(text):
    text = C1_RE.sub(as_cp1252, text)
    text = NEXT_FILE_HEADING_RE.sub('', text)
    return END_RULE_TAIL_RE.sub('', text)


def repair_imported_text(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    messages = PatchMessage.objects.using(schema_editor.connection.alias)
    for message in messages.only('title', 'body_plaintext', 'body_markdown'):
        changed = []
        for field in ('title', 'body_plaintext', 'body_markdown'):
            text = getattr(message, field)
            if text and repaired(text) != text:
                setattr(message, field, repaired(text))
                changed.append(field)
        if changed:
            message.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0006_patch_tags'),
    ]

    operations = [
        migrations.RunPython(repair_imported_text, migrations.RunPython.noop),
    ]
