"""
Credit Baldio's pages on three messages that credited Allakhazam: April 30 and May 22, 2003, and April 13, 2004.

Baldio's pages for April 29 and May 20, 2003 and April 7, 2004, which the Internet Archive saved in July 2003 and
September 2004, have the same text (Baldio's April 29 page adds the heading "Patch:", and its April 7 page lacks
the sign-off). The Internet Archive has no copy of Allakhazam's patch pages before 2005, so Baldio's are the
earliest dated copies, as in 0053. Baldio goes to the top of each list; the others keep their order after it.
The dates stay Allakhazam's: Baldio's date is recorded as a date given elsewhere, and the notes say so.

Only messages whose sources and notes are still as they were are changed. Undoing this removes what it added.
"""
import datetime

from django.db import migrations

BEFORE = ['Allakhazam', "Dolalin's eq-archives", 'TAKP wiki']
# slug: (Baldio's page, Baldio's date, its note on the source, note for the date claim)
CHANGES = {
    '2003-04-30-1': ('http://www.tski.co.jp/baldio/patch/20030429.html', datetime.date(2003, 4, 29),
                     'Adds the heading "Patch:".', "Baldio, a Japanese site, dates it a day before Allakhazam's date."),
    '2003-05-22-1': ('http://www.tski.co.jp/baldio/patch/20030520.html', datetime.date(2003, 5, 20),
                     '', "Baldio, a Japanese site, dates it two days before Allakhazam's date."),
    '2004-04-13-1': ('http://www.tski.co.jp/baldio/patch/20040407.html', datetime.date(2004, 4, 7),
                     'Lacks the sign-off, "- The EverQuest Team".',
                     "Baldio, a Japanese site, dates it six days before Allakhazam's date."),
}


def _notes(day):
    return f"The date in the title is Allakhazam's; Baldio dates it {day:%B} {day.day}, {day.year}."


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
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (url, day, source_note, claim_note) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug, source_notes='').first()
        if message is None or _names(message) != BEFORE:
            continue  # changed since this was written; leave it for a person to look at
        for source in message.sources.order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=0, name='Baldio', url=url, note=source_note)
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=day, source_name='Baldio',
                                             defaults={'source_url': url, 'note': claim_note})
        message.source_notes = _notes(day)
        message.save(update_fields=['source_notes'])


def uncredit(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    for slug, (url, day, source_note, claim_note) in CHANGES.items():
        message = PatchMessage.objects.filter(slug=slug, source_notes=_notes(day)).first()
        if message is None or _names(message) != ['Baldio'] + BEFORE:
            continue
        message.sources.filter(name='Baldio', url=url).delete()
        _number(message, BEFORE)
        PatchDateClaim.objects.filter(patch_message=message, claimed_date=day, source_name='Baldio',
                                      note=claim_note).delete()
        message.source_notes = ''
        message.save(update_fields=['source_notes'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0059_notes_on_forum_date_lines_and_joined_posts'),
    ]

    operations = [
        migrations.RunPython(credit, uncredit),
    ]
