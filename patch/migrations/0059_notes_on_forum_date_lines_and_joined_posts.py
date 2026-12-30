"""
Add notes to eight forum-credited messages, after the comparison with the thread pages saved in December 2026.

Two posts open with a date line naming a day other than the thread's title, as 2023-01-19-1's does (0041). Their
dates stay as they are; the note gives the date line, the title's date and the posting time.

Six messages join the thread's first two posts, both by the same poster: the second carries on the notes (in
2017-02-15-1 it says the forum copy is newer than the in-game one). The note says so and gives the second post's time.

Each note is added after the message's notes, and only when it isn't there yet. Undoing this takes it off again.
"""
from django.db import migrations

NOTES = {
    '2019-09-18-1': 'The post opens with the date line "September 10, 2019", eight days before the date in the '
                    'thread\'s title. The thread\'s title gives September 18, 2019, the date used here; the post went '
                    'up September 16, 2019 at 4:05 PM PT.',
    '2020-02-14-1': 'The post opens with the date line "February 13, 2020", a day before the date in the thread\'s '
                    'title; it went up that day, February 13, 2020 at 6:46 PM PT. The thread\'s title gives '
                    'February 14, 2020, the date used here.',
    '2015-09-23-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'September 22, 2015 at 7:02 PM PT, carries on the notes.',
    '2016-01-20-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'January 19, 2016 at 9:09 PM PT, carries on the notes.',
    '2016-05-18-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'May 17, 2016 at 6:12 PM PT, carries on the notes.',
    '2016-08-17-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'August 16, 2016 at 6:14 PM PT, carries on the notes.',
    '2017-02-15-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'February 15, 2017 at 11:33 AM PT, says the in-game patch notes are an older version and the '
                    'forum\'s is the most up to date.',
    '2017-09-20-1': 'The text joins the thread\'s first two posts, both by the same poster; the second, posted '
                    'September 20, 2017 at 6:39 AM PT, carries on the notes.',
}


def forward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, note in NOTES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or note in message.source_notes:
            continue
        message.source_notes = f'{message.source_notes} {note}'.strip()
        message.save(update_fields=['source_notes'])


def backward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, note in NOTES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or not message.source_notes.endswith(note):
            continue
        message.source_notes = message.source_notes[:-len(note)].rstrip()
        message.save(update_fields=['source_notes'])


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0058_forum_post_text_for_5_messages'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
