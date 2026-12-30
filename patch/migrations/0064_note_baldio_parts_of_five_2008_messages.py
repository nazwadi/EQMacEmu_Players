"""
Note on five 2008 messages that Baldio has a part of each as its own message, under the day that part was posted.

These messages have no source yet; their text, from the EverQuest live patch archive (the patcheq files), joins
several days' notes, and already marks most parts with their day. Baldio's pages have one of those parts each, with
the same text. Listing Baldio as a source would credit it with the whole message, so the fact goes in the notes.

Each note is added after the message's notes, and only when it isn't there yet. Undoing this takes it off again.
"""
from django.db import migrations

NOTES = {
    '2008-06-03-1': 'Baldio has the part from "Living Legacy Highlights" on, which this text gives as "from June 2, '
                    '2008", as its own message dated June 2, 2008, without the sign-off.',
    '2008-06-19-1': 'Baldio has the Whizzlebang Twempt hotfix, which this text dates 6/16/2008, as its own message '
                    'dated June 16, 2008, without the sign-off.',
    '2008-07-17-1': 'Baldio has the four lines under "Previously Updated", from "Laiyken should once again allow you '
                    'in to Crystallos", as its own message dated July 12, 2008, headed "Hotfix:" and without the '
                    'sign-off.',
    '2008-10-29-1': 'Baldio has the Haunting of Norrath part of the highlights, to "Here are the Halloween Activities '
                    'you can participate for EverQuest this season!", as its own message dated October 24, 2008. It '
                    'opens "The Haunting of Norrath is here from October 24th through November 7th:" where this text '
                    'has "The Haunting of Norrath continues until Novemeber 7th."',
    '2008-11-21-1': 'Baldio has the part from "Test Server" on, which this text dates 11/20/2008, as its own message '
                    'dated November 20, 2008, without the sign-off.',
}


def forward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, note in NOTES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or note in (message.source_notes or ''):
            continue
        message.source_notes = f'{message.source_notes or ""} {note}'.strip()
        message.save(update_fields=['source_notes'])


def backward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, note in NOTES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or not (message.source_notes or '').endswith(note):
            continue
        message.source_notes = message.source_notes[:-len(note)].rstrip()
        message.save(update_fields=['source_notes'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0063_add_four_baldio_messages_from_the_missing_list'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
