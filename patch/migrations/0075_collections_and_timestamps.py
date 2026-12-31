"""
Two collections, read from a message's type, and when messages are added and corrected.

- Two new types: change notice (patch history, with patch and hotfix) and developer post (context, with news and
  press release). The stored types of the messages on the site don't change here; 0076 moves some of them.
- PatchMessage.created_at, updated_at and text_corrected_at. The messages already on the site get none: when they
  were added or last changed wasn't recorded, so the three stay empty on them rather than being given the day this
  migration ran. created_at and updated_at are added to the database as plain columns, and are auto_now_add and
  auto_now only in the model, because Django fills an added auto_now or auto_now_add column with the present time
  on every existing row.
- KnownMissingMessage.patch_type, with the same types, so the coverage page can list missing context apart from
  missing patch history. The nine entries listed now are given theirs by matching their description exactly: the
  six whose note begins "A developer post, not a patch message" are developer posts, the two Phase 4 beta messages
  are news, and the Test Server update is a patch (the default). An entry is changed only if its description
  and note are still as they are now.

Undoing this removes the three times, the entries' types and the two new types.
"""
from django.db import migrations, models

TYPES = [
    ('patch', 'Patch'),
    ('hotfix', 'Hotfix'),
    ('change_notice', 'Change notice'),
    ('press_release', 'Press Release'),
    ('news', 'News'),
    ('developer_post', 'Developer post'),
]
RULE = ('A change notice is an official statement that a change to the game or client was made, or goes live on a '
        'stated date, whoever posted it, outside a patch message. Promises or plans ("will change next patch") are '
        'context. A developer post is developer commentary (forum post, Q&A, letter) that doesn\'t itself state a '
        'change.')
PATCH_TYPE_HELP = ('Patch, hotfix and change notice are patch history; news, press release and developer post are '
                   'context. ' + RULE + ' The importer sets only patch, hotfix, press release and news: set change '
                   'notices and developer posts by hand.')
CREATED_HELP = 'When the message was added to the site; empty if it was added before this was recorded'
UPDATED_HELP = 'When the message was last changed; empty if it hasn\'t changed since this was recorded'

DEVELOPER_POST_NOTE = 'A developer post, not a patch message'
# (description, how its note begins, its type)
MISSING_TYPES = [
    ("A developer's letter about pet upgrades, on Casters Realm", DEVELOPER_POST_NOTE, 'developer_post'),
    ('Developer comments on enchanter spell changes, part 2', DEVELOPER_POST_NOTE, 'developer_post'),
    ('Developer questions and answers on the official EverQuest website (pets and experience, and more)',
     DEVELOPER_POST_NOTE, 'developer_post'),
    ("A developer's post on the official EverQuest forum, as reposted on Usenet", DEVELOPER_POST_NOTE,
     'developer_post'),
    ('Developer questions and answers on the official EverQuest website (spell fizzles, and more)',
     DEVELOPER_POST_NOTE, 'developer_post'),
    ('"EverQuest Third Anniversary State of the Game part 2", on the official message boards', DEVELOPER_POST_NOTE,
     'developer_post'),
    ('Welcome message for Phase 4 of the beta test, shown on the test server', 'Undated. eq-archives places it',
     'news'),
    ('Character restoration instructions for Phase 3.0 and 3.5 players', 'Undated. eq-archives places it', 'news'),
    ('Test Server update (it says it applies only to the Test Server)', 'The only copy found is in Japanese.',
     'patch'),
]


def set_missing_types(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for description, note_start, patch_type in MISSING_TYPES:
        for entry in KnownMissingMessage.objects.filter(description=description, patch_type='patch'):
            if entry.note.startswith(note_start) and entry.patch_type != patch_type:
                entry.patch_type = patch_type
                entry.save(update_fields=['patch_type'])


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0074_source_keys_and_path_redirects'),
    ]

    operations = [
        migrations.AlterField(
            model_name='patchmessage',
            name='patch_type',
            field=models.CharField(choices=TYPES, default='patch', help_text=PATCH_TYPE_HELP, max_length=20),
        ),
        # In the database, plain columns, so the rows already on the site are left empty (see above); in the
        # model, auto_now_add and auto_now
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AddField(
                    model_name='patchmessage',
                    name='created_at',
                    field=models.DateTimeField(help_text=CREATED_HELP, null=True),
                ),
                migrations.AddField(
                    model_name='patchmessage',
                    name='updated_at',
                    field=models.DateTimeField(help_text=UPDATED_HELP, null=True),
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name='patchmessage',
                    name='created_at',
                    field=models.DateTimeField(auto_now_add=True, help_text=CREATED_HELP, null=True),
                ),
                migrations.AddField(
                    model_name='patchmessage',
                    name='updated_at',
                    field=models.DateTimeField(auto_now=True, help_text=UPDATED_HELP, null=True),
                ),
            ],
        ),
        migrations.AddField(
            model_name='patchmessage',
            name='text_corrected_at',
            field=models.DateTimeField(
                blank=True, editable=False, null=True,
                help_text="When the message's header or text was last corrected. Set when either changes on a "
                          "message already on the site; a data migration that corrects text sets it with "
                          "mark_text_corrected()."),
        ),
        migrations.AddField(
            model_name='knownmissingmessage',
            name='patch_type',
            field=models.CharField(
                choices=TYPES, default='patch', max_length=20,
                help_text='What it would be on the site, which gives its collection, as for a message. ' + RULE),
        ),
        migrations.RunPython(set_missing_types, migrations.RunPython.noop),
    ]
