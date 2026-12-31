"""
Give each source profile a stored key, the address part of its page (/patch/source/<key>/), and add the table of
moved addresses (PathRedirect).

Each existing profile gets the key its name gives today: its words in lower case joined by hyphens, with dots,
colons and slashes read as breaks ("Usenet: alt.games.everquest" is usenet-alt-games-everquest), the addresses
the source pages had before the key was stored. From here on a key is made once, when a profile is added, and
renaming the source never changes it. If two profiles' names give the same key, the migration stops and names
them, so the key is chosen by hand rather than by a rule nobody can see.

Undoing this removes the keys and the redirect table.
"""
import re

from django.db import migrations, models
from django.utils.text import slugify


def key_for(name):
    # A copy of patch.utils.source_key as it is when this migration is written, so later changes to it don't
    # change what this migration does
    return slugify(re.sub(r'[.:/]', ' ', name or '')) or 'source'


def store_keys(apps, schema_editor):
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    profiles = list(SourceProfile.objects.order_by('name'))
    by_key = {}
    for profile in profiles:
        by_key.setdefault(key_for(profile.name), []).append(profile.name)
    shared = {key: names for key, names in by_key.items() if len(names) > 1}
    if shared:
        raise RuntimeError('These source profiles would share a key; give one of each a different name, or set '
                           'its key by hand, and run the migration again: '
                           + '; '.join(f'{key}: {", ".join(names)}' for key, names in sorted(shared.items())))
    for profile in profiles:
        profile.key = key_for(profile.name)
        profile.save(update_fields=['key'])


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0073_fold_neriak_march_6_2001_into_a_note'),
    ]

    operations = [
        migrations.AddField(
            model_name='sourceprofile',
            name='key',
            # No index yet: MySQL and MariaDB create a new field's index at the end of the migration, so with one
            # here the field would end with both it and the unique index below, and undoing the migration would
            # fail making it again. The unique index is the field's only one.
            field=models.SlugField(max_length=100, null=True, db_index=False),
        ),
        migrations.RunPython(store_keys, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='sourceprofile',
            name='key',
            field=models.SlugField(blank=True, help_text="The source page's address, /patch/source/<key>/. Made from the name when the profile is added, if left blank, and never changed after: renaming the source keeps its address.", max_length=100, unique=True),
        ),
        migrations.CreateModel(
            name='PathRedirect',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_path', models.CharField(help_text="The address that moved: a path from the site's root, such as /patch/old-page/, without the domain or query string", max_length=255, unique=True)),
                ('new_path', models.CharField(blank=True, help_text='Where it is now: a path such as /patch/new-page/, or a full address. Blank: the page is gone (410 Gone)', max_length=500)),
                ('permanent', models.BooleanField(default=True, help_text='Checked: 301, moved for good. Unchecked: 302')),
                ('note', models.CharField(blank=True, default='', help_text='Why it moved, for staff', max_length=255)),
            ],
            options={
                'ordering': ['old_path'],
            },
        ),
    ]
