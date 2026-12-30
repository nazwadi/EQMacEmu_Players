"""
List Baldio's pages as copies of part of two messages credited to Allakhazam.

Baldio's page for December 17, 2003 has, as its own message, the Gates of Discord part of January 22, 2004's
message (from "Gates of Discord" to "the digital version of the expansion."). Its page for May 26, 2004 has
May 27, 2004's message from "Headlines!" on, without the PC Gamer shield, and adds one line. The Internet Archive
saved them in July and September 2004. The note on each copy says which part it has and Baldio's date. The text,
the dates and the credit stay as they are.

Only messages whose sources are still as they were are changed. Undoing this removes the two copies.
"""
from django.db import migrations

BEFORE = ['Allakhazam', "Dolalin's eq-archives", 'TAKP wiki']
COPIES = {
    '2004-01-22-1': ('http://www.tski.co.jp/baldio/patch/20031217.html',
                     'Has only the part from "Gates of Discord" to "the digital version of the expansion.", as its own '
                     'message dated December 17, 2003.'),
    '2004-05-27-1': ('http://www.tski.co.jp/baldio/patch/20040526.html',
                     'Has only the part from "Headlines!" on, without the PC Gamer shield, as its own message dated '
                     'May 26, 2004. It adds "There have been numerous collision system fixes and improvements."'),
}


def _names(message):
    return list(message.sources.order_by('position').values_list('name', flat=True))


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    for slug, (url, note) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or _names(message) != BEFORE:
            continue
        for source in message.sources.filter(position__gte=1).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=1, name='Baldio', url=url, note=note)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (url, note) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or _names(message) != ['Allakhazam', 'Baldio'] + BEFORE[1:]:
            continue
        message.sources.filter(name='Baldio', url=url, note=note).delete()
        for source in message.sources.filter(position__gte=2).order_by('position'):
            source.position -= 1
            source.save(update_fields=['position'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0061_redate_eye_of_zomm_fix_to_2005_12_13'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
