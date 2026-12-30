"""
Credit the earliest copy found on 17 messages that credited Allakhazam (or, for one, the Project 1999 wiki)
while an older copy with the same text was listed after it: eqic.net's patch archive, which the Internet
Archive saved on February 10, 2001, or Baldio's pages, which it first saved in 2003. (Four of those Baldio pages,
November 21 to December 19, 2000, are known from the Project 1999 wiki, which names them as where its text came
from; their notes don't say what Baldio's page gives.) The Internet Archive has no copy of Allakhazam's patch pages before 2005, the same reason eqtrade.com is credited on 1999-09-28-1 and
1999-04-06-2. The earlier copy moves to the top of the list; the others keep their order after it. Where the
title's time or date comes from the copy that was credited before, the message's notes say so.
Undoing this puts each list back in its earlier order and removes those notes.
"""
from django.db import migrations

ALLAKHAZAM_TIME = "The time in the title is Allakhazam's; {} gives only the day."
TIME_ONLY = "The time in the title is Allakhazam's."
# slug: (source to credit, earlier order of the source names, note for the message)
CHANGES = {
    '1999-09-13-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '1999-12-01-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '1999-12-08-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '2000-01-28-1': ('eqic.net', ['Project 1999 wiki', 'eqic.net', "Dolalin's eq-archives"],
                     "The time and \"Emergency Patch\" in the title are the Project 1999 wiki's heading."),
    '2000-02-03-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'],
                     "The date and time in the title are Allakhazam's; eqic.net dates it 02-2-2000."),
    '2000-02-17-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '2000-02-23-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ''),
    '2000-04-17-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '2000-04-19-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '2000-05-16-1': ('eqic.net', ['Allakhazam', 'eqic.net', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], ALLAKHAZAM_TIME.format('eqic.net')),
    '2000-08-16-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'],
                     "The date and time in the title are Allakhazam's."),
    '2000-09-12-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'],
                     "The date and time in the title are Allakhazam's."),
    '2000-11-21-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], TIME_ONLY),
    '2000-11-29-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], TIME_ONLY),
    '2000-12-07-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], TIME_ONLY),
    '2000-12-19-1': ('Baldio', ['Allakhazam', 'Baldio', 'Project 1999 wiki', "Dolalin's eq-archives", 'TAKP wiki'], TIME_ONLY),
    '2002-04-23-1': ('Baldio', ['Allakhazam', 'Baldio', "Dolalin's eq-archives", 'TAKP wiki'],
                     "The date and time in the title are Allakhazam's."),
}


def _reorder(message, names):
    """Number the message's sources in this order of names; returns False if its sources aren't these names."""
    sources = {s.name: s for s in message.sources.all()}
    if sorted(sources) != sorted(names):
        return False
    for position, name in enumerate(names):
        source = sources[name]
        if source.position != position:
            source.position = position
            source.save(update_fields=['position'])
    return True


def credit(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (name, before, note) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        current = list(message.sources.order_by('position').values_list('name', flat=True))
        if current != before:
            continue  # changed since this was written; leave it for a person to look at
        _reorder(message, [name] + [n for n in before if n != name])
        if note and not message.source_notes:
            message.source_notes = note
            message.save(update_fields=['source_notes'])


def uncredit(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (name, before, note) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        current = list(message.sources.order_by('position').values_list('name', flat=True))
        if current != [name] + [n for n in before if n != name]:
            continue
        _reorder(message, before)
        if note and message.source_notes == note:
            message.source_notes = ''
            message.save(update_fields=['source_notes'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0052_correction_rate_limit'),
    ]

    operations = [
        migrations.RunPython(credit, uncredit),
    ]
