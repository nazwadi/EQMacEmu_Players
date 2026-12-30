"""
Credit neriak.com on 11 of the 14 messages 0069 listed it on: its copies are the earliest dated ones found. Neriak.COM
posted each the day of the message (January 9, 2001's the next morning), and the Internet Archive saved them in 2000
and 2001; there is no saved copy of Allakhazam's patch pages before 2005, and Baldio's were first saved in 2003.
neriak.com moves to the top of each list; the others keep their order after it.

Neriak.COM's heading line gives the same time as each title, so the three messages that credited Baldio no longer
need the note that the title's time is Allakhazam's.

The other three keep their credit, because the site's text has more than neriak.com's copy, or less: 2000-06-06-1 and
2001-05-30-1 have parts it lacks, and its March 6, 2001 copy is the fuller version 0071 adds.

Only messages whose sources and notes are still as they were are changed. Undoing this puts them back.
"""
from django.db import migrations

NAME = 'neriak.com'
BALDIO_NOTE = "The time in the title is Allakhazam's; Baldio gives only the day."
# slug: (the sources in their order before, the message's notes before)
CHANGES = {
    '2000-05-25-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-09-19-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-09-28-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-10-03-1': (['Allakhazam', NAME, 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-11-15-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-11-21-1': (['Baldio', NAME, 'Allakhazam', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], BALDIO_NOTE),
    '2000-11-29-1': (['Baldio', NAME, 'Allakhazam', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], BALDIO_NOTE),
    '2000-12-19-1': (['Baldio', NAME, 'Allakhazam', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], BALDIO_NOTE),
    '2001-01-09-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2001-03-14-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2001-06-27-1': (['Allakhazam', NAME, 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
}


def _names(message):
    return list(message.sources.order_by('position').values_list('name', flat=True))


def _number(message, names):
    sources = {s.name: s for s in message.sources.all()}
    for position, name in enumerate(names):
        if sources[name].position != position:
            sources[name].position = position
            sources[name].save(update_fields=['position'])


def credit(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (before, notes) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug, source_notes=notes).first()
        if message is None or _names(message) != before:
            continue
        _number(message, [NAME] + [n for n in before if n != NAME])
        if notes:
            message.source_notes = ''
            message.save(update_fields=['source_notes'])


def uncredit(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (before, notes) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug, source_notes='').first()
        if message is None or _names(message) != [NAME] + [n for n in before if n != NAME]:
            continue
        _number(message, before)
        if notes:
            message.source_notes = notes
            message.save(update_fields=['source_notes'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0069_list_neriak_copies_of_14_messages'),
    ]

    operations = [
        migrations.RunPython(credit, uncredit),
    ]
