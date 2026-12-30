"""
Give the "Last edited" time on the 44 forum-credited messages whose post the forum shows as edited, from the thread
pages saved in December 2026, as 0037 and 0058 did for the other 26. On 2016-01-20-1, which joins the thread's
first two posts, both were edited, and the note gives both times.

Only sources with no note are changed. Undoing this clears the notes it set.
"""
from django.db import migrations

NAME = 'Daybreak Games forums'
NOTES = {
    '2012-12-21-1': 'Last edited December 21, 2012 at 1:09 PM PT.',
    '2014-04-02-1': 'Last edited April 1, 2014 at 6:12 PM PT.',
    '2014-04-29-1': 'Last edited April 28, 2014 at 4:57 PM PT.',
    '2014-06-18-2': 'Last edited June 18, 2014 at 3:21 PM PT.',
    '2014-07-16-1': 'Last edited July 16, 2014 at 10:06 AM PT.',
    '2014-12-11-1': 'Last edited December 10, 2014 at 6:46 PM PT.',
    '2015-01-21-1': 'Last edited January 21, 2015 at 5:07 PM PT.',
    '2015-01-23-1': 'Last edited January 22, 2015 at 11:35 PM PT.',
    '2015-03-11-1': 'Last edited March 11, 2015 at 11:57 AM PT.',
    '2015-10-21-1': 'Last edited October 20, 2015 at 1:54 PM PT.',
    '2016-01-20-1': 'Last edited January 20, 2016 at 5:08 PM PT; the second post, January 20, 2016 at 5:05 PM PT.',
    '2016-02-17-1': 'Last edited February 23, 2016 at 9:32 AM PT.',
    '2016-03-23-1': 'Last edited March 22, 2016 at 4:25 PM PT.',
    '2016-04-22-1': 'Last edited April 25, 2016 at 3:08 PM PT.',
    '2016-06-15-1': 'Last edited June 15, 2016 at 3:16 PM PT.',
    '2016-11-16-1': 'Last edited November 16, 2016 at 3:51 AM PT.',
    '2017-02-15-1': 'Last edited February 16, 2017 at 11:41 AM PT.',
    '2017-04-19-1': 'Last edited April 19, 2017 at 8:59 AM PT.',
    '2017-04-20-1': 'Last edited April 20, 2017 at 4:35 PM PT.',
    '2017-04-25-1': 'Last edited April 25, 2017 at 1:04 PM PT.',
    '2017-05-18-1': 'Last edited May 18, 2017 at 4:34 PM PT.',
    '2017-07-19-1': 'Last edited July 19, 2017 at 4:33 PM PT.',
    '2017-07-25-1': 'Last edited July 26, 2017 at 5:10 PM PT.',
    '2017-09-20-1': 'Last edited September 20, 2017 at 9:49 AM PT.',
    '2017-11-15-1': 'Last edited November 16, 2017 at 9:33 PM PT.',
    '2017-12-14-1': 'Last edited January 2, 2018 at 12:43 PM PT.',
    '2018-03-19-1': 'Last edited March 20, 2018 at 11:50 AM PT.',
    '2019-01-16-1': 'Last edited January 15, 2019 at 11:42 AM PT.',
    '2019-02-20-1': 'Last edited February 21, 2019 at 9:00 AM PT.',
    '2019-03-19-1': 'Last edited March 19, 2019 at 10:15 AM PT.',
    '2019-05-15-1': 'Last edited May 16, 2019 at 9:27 AM PT.',
    '2019-06-19-1': 'Last edited June 19, 2019 at 6:02 AM PT.',
    '2019-07-17-1': 'Last edited July 18, 2019 at 10:52 AM PT.',
    '2019-09-18-1': 'Last edited September 18, 2019 at 8:21 AM PT.',
    '2019-12-20-1': 'Last edited December 20, 2019 at 9:04 AM PT.',
    '2020-03-12-1': 'Last edited March 12, 2020 at 4:53 PM PT.',
    '2020-03-18-1': 'Last edited March 18, 2020 at 10:44 AM PT.',
    '2020-03-19-1': 'Last edited March 19, 2020 at 10:29 AM PT.',
    '2020-05-20-1': 'Last edited May 18, 2020 at 7:53 PM PT.',
    '2021-02-17-1': 'Last edited February 16, 2021 at 11:54 AM PT.',
    '2021-03-16-1': 'Last edited March 16, 2021 at 11:01 AM PT.',
    '2021-05-27-1': 'Last edited May 27, 2021 at 4:14 PM PT.',
    '2021-10-28-1': 'Last edited October 28, 2021 at 10:00 AM PT.',
    '2022-06-22-1': 'Last edited June 22, 2022 at 2:27 PM PT.',
}


def forward(apps, schema_editor):
    PatchSource = apps.get_model('patch', 'PatchSource')
    for slug, note in NOTES.items():
        PatchSource.objects.filter(patch_message__slug=slug, position=0, name=NAME, note='').update(note=note)


def backward(apps, schema_editor):
    PatchSource = apps.get_model('patch', 'PatchSource')
    for slug, note in NOTES.items():
        PatchSource.objects.filter(patch_message__slug=slug, position=0, name=NAME, note=note).update(note='')


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0065_add_28_baldio_only_messages'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
