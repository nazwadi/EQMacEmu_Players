"""
Two news messages become change notices, because they state a change and the game's patch histories list them
among their patch messages:

- August 10, 1999: the Box of Abu-Kar will not be removed from players' inventories after all (the Project 1999
  wiki and Dolalin's eq-archives).
- January 18, 2006 (2): rollbacks after that morning's update error (Allakhazam and the TAKP wiki).

Five other news messages are listed by the patch histories too but state no change (merchant tips, a list of
players removed from the beta, a congratulation, condolences, a server crash). They stay news, with a note saying
which patch histories list them.

Only messages still as earlier migrations left them are changed. Undoing this reverses both.
"""
from django.db import migrations

CHANGE_NOTICES = ['1999-08-10-1', '2006-01-18-2']

NOTE = ('{} list{} it among {} patch messages. The archive keeps it as news because it states no change to the '
        'game.')
LISTED_BY = {
    '1999-02-19-1': "The Project 1999 wiki and Dolalin's eq-archives",
    '1999-02-22-1': "The Project 1999 wiki and Dolalin's eq-archives",
    '2000-03-22-1': "The Project 1999 wiki and Dolalin's eq-archives",
    '2001-09-11-1': "Allakhazam, the Project 1999 wiki, Dolalin's eq-archives and the TAKP wiki",
    '2002-06-12-2': "Allakhazam, Dolalin's eq-archives and the TAKP wiki",
}


def note_for(slug):
    return NOTE.format(LISTED_BY[slug], '', 'their')


def apply(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.filter(slug__in=CHANGE_NOTICES, patch_type='news').update(patch_type='change_notice')
    for slug in LISTED_BY:
        message = PatchMessage.objects.filter(slug=slug, patch_type='news').first()
        if message is None or note_for(slug) in (message.source_notes or ''):
            continue
        notes = (message.source_notes or '').rstrip()
        PatchMessage.objects.filter(pk=message.pk).update(
            source_notes=f'{notes} {note_for(slug)}' if notes else note_for(slug))


def undo(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.filter(slug__in=CHANGE_NOTICES, patch_type='change_notice').update(patch_type='news')
    for slug in LISTED_BY:
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or note_for(slug) not in (message.source_notes or ''):
            continue
        notes = message.source_notes.replace(f' {note_for(slug)}', '').replace(note_for(slug), '')
        PatchMessage.objects.filter(pk=message.pk).update(source_notes=notes)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0083_beta_era'),
    ]

    operations = [
        migrations.RunPython(apply, undo),
    ]
