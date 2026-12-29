"""
List eqic.net's patch archive (as the Internet Archive saved it on February 10, 2001) as another copy on the 21
messages already here that it also has, after each one's credited source. Where eqic.net dates a message
differently, its date is recorded as a date given elsewhere; small differences in wording are noted on the copy.
Undoing this removes the copies and dates again.
"""
import datetime

from django.db import migrations

EQIC = 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm'
CLAIM_NOTE = "eqic.net's date"
# slug: (note on the copy, the date eqic.net gives when it differs)
COPIES = {
    '1999-09-13-1': ('', None),
    '1999-09-22-1': ('Dated 09-21-99 there. Opens "The following changes were introduced with this patch:" and ends "- The EverQuest Team".', datetime.date(1999, 9, 21)),
    '1999-09-24-1': ('Dated 09-23-99 there, headed "Test Server Update:".', datetime.date(1999, 9, 23)),
    '1999-09-28-1': ('Ends "- The EverQuest Team".', None),
    '1999-10-14-1': ('', None),
    '1999-10-28-1': ('Lacks the line about the "Misses" chat filter and runs some words together.', None),
    '1999-12-01-1': ('', None),
    '1999-12-08-1': ('', None),
    '1999-12-21-1': ('Ends "- The EverQuest Team".', None),
    '2000-01-20-1': ('', None),
    '2000-01-28-1': ('Dated 01-28-99 there, between its messages of February 2 and January 20, 2000.', None),
    '2000-02-03-1': ('Dated 02-2-2000 there.', datetime.date(2000, 2, 2)),
    '2000-02-17-1': ('', None),
    '2000-02-23-1': ('', None),
    '2000-03-21-1': ('', None),
    '2000-03-22-1': ('', None),
    '2000-03-29-1': ('Headed "***TODAY\'S PATCH***".', None),
    '2000-04-17-1': ('', None),
    '2000-04-19-1': ('', None),
    '2000-04-28-1': ('Has a "*Patch Today*" heading and opening line, and ends "Thank you! - The EverQuest Team".', None),
    '2000-05-16-1': ('', None),
}


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (note, claimed) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or message.sources.filter(url=EQIC).exists():
            continue
        for source in message.sources.filter(position__gte=1).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=1, name='eqic.net', url=EQIC, note=note)
        if claimed is not None:
            PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=claimed, source_name='eqic.net',
                                                 defaults={'source_url': EQIC, 'note': CLAIM_NOTE})


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (note, claimed) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        if claimed is not None:
            PatchDateClaim.objects.filter(patch_message=message, claimed_date=claimed, source_name='eqic.net',
                                          source_url=EQIC).delete()
        removed = message.sources.filter(url=EQIC, name='eqic.net', note=note).first()
        if removed is None:
            continue
        position = removed.position
        removed.delete()
        for source in message.sources.filter(position__gt=position).order_by('position'):
            source.position -= 1
            source.save(update_fields=['position'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0048_add_13_translated_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
