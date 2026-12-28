"""
Give each message a list of sources instead of a single one, so every copy of its text that is known can be
recorded. The first in the list is the source credited: the earliest copy found.

Each message's source moves into the list as its first entry. Undoing this moves the first entry back.
"""
import django.db.models.deletion
from django.db import migrations, models


def move_into_list(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchSource.objects.bulk_create(
        PatchSource(patch_message_id=pk, position=0, name=name, url=url, translated_from=language)
        for pk, name, url, language in PatchMessage.objects.exclude(source_name='')
        .values_list('pk', 'source_name', 'source_url', 'translated_from'))


def move_back(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    for source in PatchSource.objects.order_by('patch_message_id', '-position', '-id'):
        # The last written for each message is its first by position.
        PatchMessage.objects.filter(pk=source.patch_message_id).update(
            source_name=source.name, source_url=source.url, translated_from=source.translated_from)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0028_redate_smedley_update_and_note_april_1999_dates'),
    ]

    operations = [
        migrations.CreateModel(
            name='PatchSource',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('position', models.PositiveSmallIntegerField(default=0, help_text='Its place in the list. The first is credited as the source, so put the earliest copy found first.')),
                ('name', models.CharField(help_text='Where the text was found, such as Allakhazam or the Daybreak Games forums', max_length=100)),
                ('url', models.URLField(blank=True, default='', help_text='The page or file it was found on', max_length=500)),
                ('translated_from', models.CharField(blank=True, default='', help_text='The language this copy is in, if it is a translation, such as Japanese. Leave empty for the original English.', max_length=50)),
                ('posted', models.CharField(blank=True, default='', help_text='When this copy was posted, as it gives it, such as "April 28, 1999 at 22:37 CST"', max_length=100)),
                ('note', models.CharField(blank=True, default='', help_text='Anything else about this copy, such as that it has only part of the text', max_length=255)),
                ('patch_message', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='sources', to='patch.patchmessage')),
            ],
            options={
                'ordering': ['position', 'id'],
                'indexes': [models.Index(fields=['patch_message', 'position'], name='patch_patch_patch_m_46f666_idx')],
            },
        ),
        migrations.RunPython(move_into_list, move_back),
        migrations.RemoveField(
            model_name='patchmessage',
            name='source_name',
        ),
        migrations.RemoveField(
            model_name='patchmessage',
            name='source_url',
        ),
        migrations.RemoveField(
            model_name='patchmessage',
            name='translated_from',
        ),
    ]
