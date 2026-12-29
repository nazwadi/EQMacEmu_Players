"""
Notes on two messages that 0040 added, as the site owner asked (2026-12-29).

2023-01-19-1: its post opens with the date line "January 18, 2023", a day before the date in the thread's title, so
the note now says the text may have been written then. The message stays dated January 19, 2023, as the title and
the posting time give.

2023-03-20-1, the notice "Update: Further Clarification on Recent AA Changes": the note says where it was posted,
and that it isn't known whether the game client's patch message showed it too.

Each note is changed only while it still has the text 0040 gave it; undoing this puts that text back.
"""
from django.db import migrations

NOTES = [
    {
        'slug': '2023-01-19-1',
        'old': 'The post opens with the date line "January 18, 2023"; the thread\'s title and its posting time '
               '(January 19, 2023 at 2:16 PM PT) give January 19, 2023.',
        'new': 'The post opens with the date line "January 18, 2023", a day before the date in the thread\'s title, '
               'so the text may have been written on January 18. The thread\'s title and its posting time '
               '(January 19, 2023 at 2:16 PM PT) both give January 19, 2023, the date used here.',
    },
    {
        'slug': '2023-03-20-1',
        'old': '',
        'new': 'Posted to the Game Update Notes (Live) board of the EverQuest forums, where the game update and '
               'hotfix notes are posted. Whether the game client\'s patch message also showed it isn\'t known.',
    },
]


def _switch(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for n in NOTES:
        notes_from, notes_to = (n['old'], n['new']) if forward else (n['new'], n['old'])
        PatchMessage.objects.filter(slug=n['slug'], source_notes=notes_from).update(source_notes=notes_to)


def forward(apps, schema_editor):
    _switch(apps, True)


def backward(apps, schema_editor):
    _switch(apps, False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0040_add_100_forum_threads'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
