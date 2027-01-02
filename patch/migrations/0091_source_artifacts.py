"""
Source artifacts: records of files anyone can fetch byte for byte from a pinned public address (a file at a commit
of a public GitHub repository, or an Internet Archive id_ capture), named by their SHA-256, with the message
sources each provably supports; and MessageImport, which message import_patches added from which registered file.

Schema only: the records come from manage.py register_artifacts (patch/data/source_artifacts.tsv), which fetches
each address and checks its checksum. Undoing the migration drops both tables and their records; the messages and
their sources are untouched.
"""

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0090_message_text_sha256'),
    ]

    operations = [
        migrations.CreateModel(
            name='SourceArtifact',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sha256', models.CharField(editable=False, help_text="The SHA-256 of the file's bytes, as fetched: its identity and its address. Never changed.", max_length=64, unique=True, validators=[django.core.validators.RegexValidator('^[0-9a-f]{64}$', 'A SHA-256 checksum: 64 lower-case hex digits.')])),
                ('size', models.PositiveBigIntegerField(editable=False, help_text='Its size in bytes')),
                ('kind', models.CharField(choices=[('git', 'A file at a pinned commit of a public GitHub repository'), ('wayback', 'An Internet Archive capture, as the site served it')], editable=False, max_length=10)),
                ('fetch_url', models.URLField(editable=False, help_text='The pinned address that returns exactly these bytes: raw.githubusercontent.com at a commit, or a web.archive.org id_ capture', max_length=1000)),
                ('repository', models.CharField(blank=True, default='', editable=False, help_text='For a repository file: owner/name on GitHub', max_length=200)),
                ('commit', models.CharField(blank=True, default='', editable=False, help_text='For a repository file: the commit that gave the file these bytes', max_length=40)),
                ('path', models.CharField(blank=True, default='', editable=False, help_text='For a repository file: its path in the repository', max_length=500)),
                ('original_url', models.URLField(blank=True, default='', editable=False, help_text='For a capture: the address captured, as the Internet Archive records it', max_length=1000)),
                ('timestamp', models.CharField(blank=True, default='', editable=False, help_text="For a capture: the capture's 14-digit timestamp (UTC)", max_length=14)),
                ('also_at', models.TextField(blank=True, default='', editable=False, help_text='Other pinned addresses found to return the same bytes, one a line (another capture with the same bytes)')),
                ('dated', models.DateTimeField(editable=False, help_text="When these bytes came to be where they're fetched from: the commit's date for a repository file, the capture's time for a capture")),
                ('published', models.BooleanField(default=False, help_text='Shown to everyone when checked; only staff see it until then')),
                ('note', models.CharField(blank=True, default='', help_text='Anything else about it, in one line', max_length=255)),
                ('registered_at', models.DateTimeField(auto_now_add=True, help_text='When it was registered here')),
                ('copies', models.ManyToManyField(blank=True, help_text="Messages' sources this file provably is: the same address, and for a capture of a page, the message's text found in it", related_name='artifacts', to='patch.patchsource')),
                ('source', models.ForeignKey(blank=True, help_text='The source it is a copy from, if it is one the archive describes', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='artifacts', to='patch.sourceprofile')),
            ],
            options={
                'verbose_name': 'source artifact',
                'ordering': ['kind', 'repository', 'path', 'original_url', 'dated', 'sha256'],
            },
        ),
        migrations.CreateModel(
            name='MessageImport',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('imported_at', models.DateTimeField(auto_now_add=True)),
                ('patch_message', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='imports', to='patch.patchmessage')),
                ('artifact', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='imports', to='patch.sourceartifact')),
            ],
            options={
                'ordering': ['imported_at', 'id'],
                'constraints': [models.UniqueConstraint(fields=('artifact', 'patch_message'), name='patch_import_once')],
            },
        ),
    ]
