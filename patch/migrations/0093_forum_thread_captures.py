# Adds an Internet Archive capture of a cited forum thread to each message it is a copy of, from
# patch/data/forum_thread_captures.tsv. Each capture was fetched raw on 2027-01-02 and the message's text found in
# it; one (2025-01-15-1) is the post before its edit, and its note says how it differs. A capture is added after
# the message's other sources, so the credit doesn't change, and only to a message that already cites that
# thread. The message's header and text are not touched.
import csv
from pathlib import Path

from django.db import migrations
from django.db.models import Max

DATA = Path(__file__).resolve().parent.parent / 'data' / 'forum_thread_captures.tsv'
NAME = 'Internet Archive'


def rows():
    with DATA.open(encoding='utf-8') as fh:
        yield from csv.DictReader((line for line in fh if not line.startswith('#')), delimiter='\t')


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    added, skipped = 0, []
    for row in rows():
        message = PatchMessage.objects.filter(slug=row['slug']).first()
        if message is None:
            skipped.append(f"{row['slug']}: no such message")
            continue
        sources = PatchSource.objects.filter(patch_message=message)
        if not sources.filter(url=row['thread_url']).exists():
            skipped.append(f"{row['slug']}: doesn't cite {row['thread_url']}")
            continue
        if sources.filter(url=row['capture_url']).exists():
            continue
        position = (sources.aggregate(m=Max('position'))['m'] or 0) + 1
        PatchSource.objects.create(patch_message=message, position=position, name=NAME, url=row['capture_url'],
                                   note=row['note'])
        added += 1
    print(f'\n    Added {added} forum thread capture(s).' + ''.join(f'\n    Skipped {s}' for s in skipped))


def remove(apps, schema_editor):
    PatchSource = apps.get_model('patch', 'PatchSource')
    for row in rows():
        PatchSource.objects.filter(patch_message__slug=row['slug'], name=NAME, url=row['capture_url']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0092_remove_body_markdown'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
