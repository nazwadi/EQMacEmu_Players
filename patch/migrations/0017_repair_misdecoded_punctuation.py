from django.db import migrations

# Seven messages from the first import (2004 and 2006) carry punctuation that an earlier encoding repair
# turned into the wrong characters. The archive has the Windows-1252 or UTF-8 punctuation shown on the
# right; every repaired spot was checked against it. Doubled apostrophes ("Veeshan’’s") are in the
# archive too, so they stay doubled.
REPAIRS = [
    ('â€˜', '‘'),  # UTF-8 read as Windows-1252 (June 16, 2006)
    ('â€™', '’'),
    ('㦙', '’t'),  # "don㦙 choose" (September 19, 2006)
    ('ĺ', '’'),    # Windows-1252 0x92 (2004)
    ('ľ', '–'),    # Windows-1252 0x96 (August 11, 2004)
]


def repaired(text):
    for damaged, original in REPAIRS:
        text = text.replace(damaged, original)
    return text


def repair_punctuation(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for message in PatchMessage.objects.using(schema_editor.connection.alias).only('title', 'body_plaintext', 'body_markdown'):
        changed = [field for field in ('title', 'body_plaintext', 'body_markdown')
                   if getattr(message, field) and repaired(getattr(message, field)) != getattr(message, field)]
        for field in changed:
            setattr(message, field, repaired(getattr(message, field)))
        if changed:
            message.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0016_split_january_18_2006_and_number_august_9_2000'),
    ]

    operations = [
        migrations.RunPython(repair_punctuation, migrations.RunPython.noop),
    ]
