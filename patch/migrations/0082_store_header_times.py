"""
Store the time 28 messages' headers give with their dates, which were stored as the day alone (midnight): for
example "February 17, 2002  3:00 am". The time is copied from each message's own header, as written, with no time
zone, like the 157 messages whose stored time already matches their header. Only the stored date changes: the
header and text are untouched.

A message changes only if it is still stored at midnight on that day and its header still says that time.
Undoing this sets them back to midnight.
"""
import datetime

from django.db import migrations

# (message, the time as its header writes it, that time)
HEADER_TIMES = [
    ('2002-02-17-1', '3:00 am', (3, 0)), ('2002-02-25-1', '3:00 am', (3, 0)), ('2002-03-21-1', '3:00 am', (3, 0)),
    ('2002-04-05-1', '3:00 am', (3, 0)), ('2002-04-23-1', '3:00 am', (3, 0)), ('2002-05-08-1', '3:00 am', (3, 0)),
    ('2002-05-10-1', '2:00 am', (2, 0)), ('2002-06-06-1', '3:00 am', (3, 0)), ('2002-07-27-1', '3:00 am', (3, 0)),
    ('2002-09-04-1', '3:00 am', (3, 0)), ('2002-09-26-1', '3:00 am', (3, 0)), ('2002-09-27-1', '1:00 am', (1, 0)),
    ('2002-10-16-1', '4:30 am', (4, 30)), ('2002-10-17-1', '3:00 am', (3, 0)), ('2002-10-25-1', '3:00 am', (3, 0)),
    ('2003-01-28-1', '3:00 am', (3, 0)), ('2003-02-06-1', '3:00 am', (3, 0)), ('2003-02-26-1', '12:00 pm', (12, 0)),
    ('2003-03-13-1', '4:00 am', (4, 0)), ('2003-04-08-1', '3:00 am', (3, 0)), ('2003-04-11-1', '3:00 am', (3, 0)),
    ('2003-04-14-1', '1:00 pm', (13, 0)), ('2003-05-14-1', '3:00 am', (3, 0)), ('2003-08-06-1', '3:00 am', (3, 0)),
    ('2003-08-06-2', '12:00 pm', (12, 0)), ('2003-08-07-1', '3:00 am', (3, 0)), ('2003-08-07-2', '7:30 pm', (19, 30)),
    ('2003-08-19-1', '10:00 pm', (22, 0)),
]


def _day(slug):
    return datetime.date(*map(int, slug.split('-')[:3]))


def store_times(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, written, (hour, minute) in HEADER_TIMES:
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or written not in ' '.join((message.header or '').split()):
            continue
        midnight = datetime.datetime.combine(_day(slug), datetime.time(0), tzinfo=datetime.timezone.utc)
        if message.patch_date != midnight:
            continue
        # update(), not save(): the stored date is metadata, not a correction of the message's text
        PatchMessage.objects.filter(pk=message.pk).update(patch_date=midnight.replace(hour=hour, minute=minute))


def restore_midnight(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, _written, (hour, minute) in HEADER_TIMES:
        stored = datetime.datetime.combine(_day(slug), datetime.time(hour, minute), tzinfo=datetime.timezone.utc)
        PatchMessage.objects.filter(slug=slug, patch_date=stored).update(patch_date=stored.replace(hour=0, minute=0))


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0081_message_references'),
    ]

    operations = [
        migrations.RunPython(store_times, restore_midnight),
    ]
