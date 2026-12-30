"""
Move the Eye of Zomm warping fix from December 13, 2006 to December 13, 2005, and list Baldio's copy of it.

Allakhazam, Dolalin's eq-archives and the TAKP wiki all head it "December 13, 2006", but Allakhazam lists it on its
2005 page (patches-2005-2.html) between its November 16 and December 21, 2005 messages. Baldio's page for
December 13, 2005 has the same text (without the sign-off), and the Internet Archive saved that page on July 16,
2006, five months before December 2006. So the year in the heading is wrong. The message moves to 2005-12-13-1, its
expansion becomes Depths of Darkhollow, the era of its neighbours, and its old address redirects to it. The header
keeps the copies' heading; the notes say why the date differs, and Allakhazam's date is recorded as one given
elsewhere. Allakhazam stays credited; Baldio is listed after it.

Only a message still holding what earlier migrations set is changed. Undoing this puts it back.
"""
import datetime

from django.db import migrations

ALLAKHAZAM_2005_2 = 'https://everquest.allakhazam.com/history/patches-2005-2.html'
BALDIO = 'http://www.tski.co.jp/baldio/patch/20051213.html'
BEFORE = ('2006-12-13-1', 'December 13, 2006', datetime.datetime(2006, 12, 13, tzinfo=datetime.timezone.utc), 2006,
          'tss')
AFTER = ('2005-12-13-1', 'December 13, 2005', datetime.datetime(2005, 12, 13, tzinfo=datetime.timezone.utc), 2005,
         'dod')
HEADER = 'December 13, 2006'
SOURCES_BEFORE = ['Allakhazam', "Dolalin's eq-archives", 'TAKP wiki']
SOURCES_AFTER = ['Allakhazam', 'Baldio', "Dolalin's eq-archives", 'TAKP wiki']
NOTES = (
    'Allakhazam, Dolalin\'s eq-archives and the TAKP wiki head it "December 13, 2006", but Allakhazam lists it on '
    'its 2005 page, between its November 16 and December 21, 2005 messages. Baldio dates it December 13, 2005, and '
    'the Internet Archive saved Baldio\'s page on July 16, 2006. The site uses December 13, 2005.')
CLAIM = (datetime.date(2006, 12, 13), 'Allakhazam', ALLAKHAZAM_2005_2,
         'Allakhazam heads it "December 13, 2006" on its 2005 page, between December 2005 messages, as do '
         "Dolalin's eq-archives and the TAKP wiki.")
BALDIO_NOTE = 'Lacks the sign-off, "- The EverQuest Team".'


def _names(message):
    return list(message.sources.order_by('position').values_list('name', flat=True))


def _swap(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    old, new = (BEFORE, AFTER) if forward else (AFTER, BEFORE)
    notes_old, notes_new = ('', NOTES) if forward else (NOTES, '')
    sources_old = SOURCES_BEFORE if forward else SOURCES_AFTER

    message = PatchMessage.objects.filter(slug=old[0], title=old[1], patch_date=old[2], header=HEADER,
                                          source_notes=notes_old, patch_number_this_date=1).first()
    if message is None or _names(message) != sources_old \
            or PatchMessage.objects.filter(slug=new[0]).exists() \
            or (forward and PatchSlugRedirect.objects.filter(old_slug=BEFORE[0]).exists()) \
            or PatchMessage.objects.filter(patch_date=new[2], patch_number_this_date=1).exists():
        return
    message.slug, message.title, message.patch_date, message.patch_year, message.expansion = new
    message.source_notes = notes_new
    message.save(update_fields=['slug', 'title', 'patch_date', 'patch_year', 'expansion', 'source_notes'])
    # The old address redirects to the new one; undoing this takes the redirect away.
    if forward:
        PatchSlugRedirect.objects.get_or_create(old_slug=BEFORE[0], defaults={'patch_message': message})
    else:
        PatchSlugRedirect.objects.filter(old_slug=BEFORE[0], patch_message=message).delete()

    sources = {s.name: s for s in message.sources.all()}
    if forward:
        PatchSource.objects.create(patch_message=message, position=1, name='Baldio', url=BALDIO, note=BALDIO_NOTE)
        for position, name in enumerate(SOURCES_AFTER):
            if name in sources and sources[name].position != position:
                sources[name].position = position
                sources[name].save(update_fields=['position'])
        date, source, url, note = CLAIM
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name=source,
                                             defaults={'source_url': url, 'note': note})
    else:
        sources['Baldio'].delete()
        for position, name in enumerate(SOURCES_BEFORE):
            if sources[name].position != position:
                sources[name].position = position
                sources[name].save(update_fields=['position'])
        date, source, url, note = CLAIM
        PatchDateClaim.objects.filter(patch_message=message, claimed_date=date, source_name=source,
                                      note=note).delete()


def redate(apps, schema_editor):
    _swap(apps, forward=True)


def undo(apps, schema_editor):
    _swap(apps, forward=False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0060_credit_baldio_on_three_2003_2004_messages'),
    ]

    operations = [
        migrations.RunPython(redate, undo),
    ]
