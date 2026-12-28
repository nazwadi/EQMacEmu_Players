"""
Add when each Daybreak Games forum thread was posted, and link to the forum's current address.

The EverQuest forums moved from forums.daybreakgames.com/eq to forums.everquest.com and kept their thread
numbers. The thread list pages of the "Game Update Notes (Live)" forum (saved 2026-12-28) give each thread's
address and the time it was started; the times here are those, in US Pacific time.

Only sources the site already credited to one of these threads change. Left out until the thread pages are
checked: 2018-12-11-2, which links to that day's game update thread rather than the hotfix thread, and
2016-05-20-1, 2017-02-21-1 and 2017-12-14-1, whose threads were started 3 to 19 days after the message's date.

A row changes only if it still has the old address and no posting time. Undoing this puts both back.
"""
from django.db import migrations

NAME = 'Daybreak Games forums'
OLD = 'https://forums.daybreakgames.com/eq/index.php?threads/'
NEW = 'https://forums.everquest.com/index.php?threads/'

# slug, the thread's path after the forum's address, when the thread was posted
THREADS = [
    ('2014-01-22-1', 'game-update-notes-january-22-2014.206898/', 'January 22, 2014 at 7:40 AM PT'),
    ('2014-01-30-1', 'hotfix-notes-january-30-2014.207221/', 'January 30, 2014 at 5:23 PM PT'),
    ('2014-02-04-1', 'hotfix-notes-february-4-2014.207364/', 'February 4, 2014 at 2:02 PM PT'),
    ('2014-02-06-1', 'hotfix-notes-february-6th-2014.207652/', 'February 6, 2014 at 12:33 PM PT'),
    ('2014-02-19-1', 'game-update-notes-february-19-2014.208298/', 'February 18, 2014 at 6:43 PM PT'),
    ('2014-02-28-1', 'hotfix-notes-february-28-2014.208637/', 'February 28, 2014 at 4:32 PM PT'),
    ('2014-03-12-1', 'game-update-notes-march-12-2014.208913/', 'March 11, 2014 at 6:45 PM PT'),
    ('2014-03-18-1', 'hotfix-notes-march-18-2014.209275/', 'March 18, 2014 at 2:18 PM PT'),
    ('2014-04-02-1', 'game-update-notes-april-2-2014.209702/', 'April 1, 2014 at 6:10 PM PT'),
    ('2014-04-29-1', 'game-update-notes-april-29-2014.210265/', 'April 28, 2014 at 4:47 PM PT'),
    ('2014-05-21-1', 'game-update-notes-may-21-2014.210874/', 'May 20, 2014 at 6:06 PM PT'),
    ('2014-05-29-1', 'hotfix-notes-may-29-2014.211101/', 'May 29, 2014 at 1:03 PM PT'),
    ('2014-06-18-1', 'game-update-notes-june-18-2014.211562/', 'June 17, 2014 at 4:42 PM PT'),
    ('2014-06-18-2', 'hotfix-notes-june-18-2014.211593/', 'June 18, 2014 at 3:21 PM PT'),
    ('2014-06-20-1', 'game-update-notes-june-20-2014.211627/', 'June 19, 2014 at 6:05 PM PT'),
    ('2014-07-02-1', 'hotfix-notes-july-2-2014.211925/', 'July 2, 2014 at 2:48 PM PT'),
    ('2014-07-16-1', 'game-update-notes-july-16-2014.212189/', 'July 15, 2014 at 6:52 PM PT'),
    ('2014-07-17-1', 'hotfix-notes-july-17-2014.212258/', 'July 17, 2014 at 12:07 PM PT'),
    ('2014-08-20-1', 'game-update-notes-august-20-2014.213039/', 'August 19, 2014 at 6:55 PM PT'),
    ('2014-09-17-1', 'game-update-notes-september-17-2014.213723/', 'September 16, 2014 at 7:07 PM PT'),
    ('2014-09-19-1', 'game-update-notes-september-19-2014.213797/', 'September 18, 2014 at 6:37 PM PT'),
    ('2014-10-28-1', 'game-update-notes-october-28-2014.214662/', 'October 27, 2014 at 6:22 PM PT'),
    ('2014-10-30-1', 'hotfix-notes-october-30-2014.214812/', 'October 30, 2014 at 1:20 PM PT'),
    ('2014-11-19-1', 'game-update-notes-november-19-2014.215265/', 'November 18, 2014 at 6:56 PM PT'),
    ('2014-11-19-2', 'hotfix-notes-november-19-2014.215289/', 'November 19, 2014 at 3:34 PM PT'),
    ('2014-11-20-1', 'hotfix-notes-november-20-2014.215329/', 'November 20, 2014 at 6:17 PM PT'),
    ('2014-11-24-1', 'hotfix-notes-november-24-2014.215433/', 'November 24, 2014 at 5:31 PM PT'),
    ('2014-11-25-1', 'hotfix-notes-november-25-2014.215454/', 'November 25, 2014 at 3:59 PM PT'),
    ('2014-12-11-1', 'game-update-notes-december-11-2014.215763/', 'December 10, 2014 at 6:18 PM PT'),
    ('2014-12-12-1', 'hotfix-notes-december-12-2014.215803/', 'December 12, 2014 at 5:50 PM PT'),
    ('2014-12-16-1', 'hotfix-notes-december-16-2014.215875/', 'December 16, 2014 at 6:07 PM PT'),
    ('2015-01-08-1', 'hotfix-notes-january-8-2015.217011/', 'January 9, 2015 at 10:23 AM PT'),
    ('2015-01-12-1', 'hotfix-notes-january-12-2015.217130/', 'January 12, 2015 at 4:46 PM PT'),
    ('2015-01-21-1', 'game-update-notes-january-21-2015.217248/', 'January 20, 2015 at 4:31 PM PT'),
    ('2015-01-23-1', 'hotfix-notes-january-23-2015.217300/', 'January 22, 2015 at 6:33 PM PT'),
    ('2015-01-28-1', 'hotfix-notes-january-28-2015.217421/', 'January 28, 2015 at 6:25 PM PT'),
    ('2015-02-25-1', 'game-update-notes-february-25-2015.218059/', 'February 24, 2015 at 5:58 PM PT'),
    ('2015-03-05-1', 'hotfix-notes-march-5-2015.218401/', 'March 5, 2015 at 12:17 PM PT'),
    ('2015-03-11-1', 'game-update-notes-march-11-2015.218647/', 'March 11, 2015 at 11:55 AM PT'),
    ('2015-03-17-1', 'hotfix-notes-march-17-2015.218807/', 'March 17, 2015 at 2:55 PM PT'),
    ('2015-03-25-1', 'game-update-notes-march-25-2015.218967/', 'March 24, 2015 at 6:00 PM PT'),
    ('2015-04-09-1', 'hotfix-notes-april-9-2015.219480/', 'April 9, 2015 at 6:12 PM PT'),
    ('2015-04-22-1', 'game-update-notes-april-22-2015.219770/', 'April 21, 2015 at 7:27 PM PT'),
    ('2015-04-29-1', 'hotfix-notes-april-29-2015.219944/', 'April 29, 2015 at 8:34 AM PT'),
    ('2015-05-19-1', 'game-update-notes-may-19-2015.220667/', 'May 18, 2015 at 8:07 PM PT'),
    ('2015-07-01-1', 'game-update-notes-july-1-2015.224468/', 'June 30, 2015 at 4:34 PM PT'),
    ('2015-07-22-1', 'game-update-notes-july-22-2015.225121/', 'July 21, 2015 at 6:25 PM PT'),
    ('2015-07-24-1', 'hotfix-notes-july-24-2015.225247/', 'July 24, 2015 at 6:44 PM PT'),
    ('2015-08-19-1', 'game-update-notes-august-19-2015.226057/', 'August 19, 2015 at 10:40 AM PT'),
    ('2015-09-23-1', 'game-update-notes-september-23-2015.226759/', 'September 22, 2015 at 7:02 PM PT'),
    ('2015-09-24-1', 'game-update-notes-september-24-2015.226826/', 'September 24, 2015 at 4:56 PM PT'),
    ('2015-10-21-1', 'game-update-notes-october-21-2015.227424/', 'October 20, 2015 at 1:54 PM PT'),
    ('2015-11-18-1', 'game-update-notes-nov-18-2015-the-broken-mirror.228194/', 'November 18, 2015 at 9:40 AM PT'),
    ('2015-11-20-1', 'game-update-notes-nov-20-2015.228268/', 'November 19, 2015 at 8:56 PM PT'),
    ('2015-11-23-1', 'hotfix-notes-nov-23-2015.228376/', 'November 23, 2015 at 3:08 PM PT'),
    ('2015-11-25-1', 'hotfix-notes-nov-25-2015.228467/', 'November 25, 2015 at 11:36 AM PT'),
    ('2015-12-02-1', 'game-update-notes-dec-2-2015.228718/', 'December 1, 2015 at 9:19 PM PT'),
    ('2015-12-09-1', 'game-update-notes-dec-9-2015.229025/', 'December 8, 2015 at 11:12 PM PT'),
    ('2015-12-16-1', 'game-update-notes-dec-16-2015.229410/', 'December 16, 2015 at 10:22 AM PT'),
    ('2016-01-20-1', 'game-update-notes-jan-20-2016.230187/', 'January 19, 2016 at 9:09 PM PT'),
    ('2016-01-22-1', 'game-update-notes-jan-22-2016.230290/', 'January 21, 2016 at 7:04 PM PT'),
    ('2016-01-26-1', 'hotfix-notes-jan-26-2016.230401/', 'January 26, 2016 at 11:05 AM PT'),
    ('2016-01-28-1', 'hotfix-notes-jan-28-2016.230453/', 'January 28, 2016 at 5:23 PM PT'),
    ('2016-02-17-1', 'game-update-notes-feb-17-2016.230797/', 'February 16, 2016 at 7:46 PM PT'),
    ('2016-02-17-2', 'hotfix-notes-feb-17-2016.230831/', 'February 17, 2016 at 2:49 PM PT'),
    ('2016-03-16-1', 'game-update-notes-mar-16-2016.231371/', 'March 15, 2016 at 12:14 PM PT'),
    ('2016-03-23-1', 'game-update-notes-mar-23-2016.231623/', 'March 22, 2016 at 4:24 PM PT'),
    ('2016-03-28-1', 'hotfix-notes-march-28-2016.231763/', 'March 28, 2016 at 6:31 PM PT'),
    ('2016-04-20-1', 'game-update-notes-april-20-2016.232137/', 'April 19, 2016 at 12:57 PM PT'),
    ('2016-04-22-1', 'game-update-notes-april-22-2016.232195/', 'April 21, 2016 at 3:30 PM PT'),
    ('2016-04-22-2', 'hotfix-notes-april-22-2016.232223/', 'April 22, 2016 at 4:11 PM PT'),
    ('2016-05-18-1', 'game-update-notes-may-18-2016.232719/', 'May 17, 2016 at 6:11 PM PT'),
    ('2016-05-24-1', 'hotfix-notes-may-24-2016.232899/', 'May 24, 2016 at 3:24 PM PT'),
    ('2016-05-26-1', 'hotfix-notes-may-26-2016.232942/', 'May 26, 2016 at 5:52 PM PT'),
    ('2016-06-15-1', 'game-update-notes-june-15-2016.233363/', 'June 14, 2016 at 4:55 PM PT'),
    ('2016-06-22-1', 'game-update-notes-june-22-2016.233542/', 'June 21, 2016 at 6:45 PM PT'),
    ('2016-07-06-1', 'game-update-notes-july-6-2016.233847/', 'July 5, 2016 at 5:47 PM PT'),
    ('2016-07-13-1', 'game-update-notes-july-13-2016.234063/', 'July 13, 2016 at 7:49 AM PT'),
    ('2016-07-29-1', 'hotfix-notes-july-29-2016.234324/', 'July 29, 2016 at 3:53 PM PT'),
    ('2016-08-17-1', 'game-update-notes-august-17-2016.234531/', 'August 16, 2016 at 6:13 PM PT'),
    ('2016-09-21-1', 'game-update-notes-september-21-2016.235002/', 'September 20, 2016 at 3:08 PM PT'),
    ('2016-10-19-1', 'game-update-notes-october-19-2016.235819/', 'October 18, 2016 at 5:38 PM PT'),
    ('2016-10-21-1', 'hotfix-notes-october-21st.235960/', 'October 21, 2016 at 12:19 PM PT'),
    ('2016-11-16-1', 'game-update-notes-november-16-2016.236577/', 'November 15, 2016 at 1:24 PM PT'),
    ('2016-12-01-1', 'hotfix-notes-december-1st.236945/', 'December 1, 2016 at 11:00 AM PT'),
    ('2016-12-14-1', 'game-update-notes-december-14-2016.237218/', 'December 13, 2016 at 5:11 PM PT'),
    ('2017-01-18-1', 'game-update-notes-january-18-2017.237833/', 'January 17, 2017 at 12:15 PM PT'),
    ('2017-02-15-1', 'game-update-notes-february-15-2017.238466/', 'February 14, 2017 at 6:57 PM PT'),
    ('2017-02-28-1', 'hotfix-notes-february-28-2017.238772/', 'February 28, 2017 at 3:44 PM PT'),
    ('2017-03-15-1', 'game-update-notes-march-15-2017.238973/', 'March 14, 2017 at 10:39 AM PT'),
    ('2017-03-22-1', 'hotfix-notes-march-22-2017.239293/', 'March 22, 2017 at 6:08 PM PT'),
    ('2017-04-19-1', 'game-update-notes-april-19-2017.239817/', 'April 18, 2017 at 11:44 AM PT'),
    ('2017-04-20-1', 'hotfix-notes-april-20-2017.239887/', 'April 20, 2017 at 4:34 PM PT'),
    ('2017-04-25-1', 'game-update-notes-april-25-2017.239984/', 'April 25, 2017 at 8:52 AM PT'),
    ('2017-05-17-1', 'game-update-notes-may-17-2017.240500/', 'May 16, 2017 at 3:06 PM PT'),
    ('2017-05-18-1', 'game-update-notes-may-18-2017.240587/', 'May 18, 2017 at 3:48 PM PT'),
    ('2017-05-24-1', 'hotfix-notes-may-24-2017.240863/', 'May 24, 2017 at 9:49 AM PT'),
    ('2017-06-02-1', 'hotfix-notes-june-2-2017.241529/', 'June 2, 2017 at 2:21 PM PT'),
    ('2017-06-06-1', 'hotfix-notes-june-6-2017.241642/', 'June 6, 2017 at 3:31 PM PT'),
    ('2017-06-09-1', 'hotfix-notes-june-9-2017.241744/', 'June 9, 2017 at 5:47 PM PT'),
    ('2017-06-21-1', 'game-update-notes-june-21-2017.242045/', 'June 20, 2017 at 3:11 PM PT'),
    ('2017-07-19-1', 'game-update-notes-july-19-2017.242705/', 'July 18, 2017 at 5:16 PM PT'),
    ('2017-07-25-1', 'hotfix-notes-july-25-2017.242875/', 'July 25, 2017 at 8:01 AM PT'),
    ('2017-07-26-1', 'hotfix-notes-july-26-2017.242911/', 'July 26, 2017 at 5:10 PM PT'),
    ('2017-08-16-1', 'game-update-notes-august-16-2017.243261/', 'August 15, 2017 at 12:50 PM PT'),
    ('2017-08-24-1', 'hotfix-notes-august-24-2017.243451/', 'August 24, 2017 at 5:26 PM PT'),
    ('2017-09-20-1', 'game-update-notes-september-20-2017.243910/', 'September 20, 2017 at 6:38 AM PT'),
    ('2017-10-18-1', 'game-update-notes-october-18-2017.244451/', 'October 18, 2017 at 1:53 PM PT'),
    ('2017-11-15-1', 'game-update-notes-november-15-2017.245183/', 'November 14, 2017 at 9:19 PM PT'),
    ('2017-11-21-1', 'hotfix-notes-november-21-2017.245355/', 'November 20, 2017 at 6:45 PM PT'),
    ('2017-12-12-1', 'game-update-notes-december-12-2017.245792/', 'December 11, 2017 at 4:14 PM PT'),
    ('2017-12-19-1', 'game-update-notes-december-19-2017.245996/', 'December 18, 2017 at 6:40 PM PT'),
    ('2018-01-04-1', 'game-update-notes-january-4-2018.246253/', 'January 3, 2018 at 4:26 PM PT'),
    ('2018-01-17-1', 'game-update-notes-january-17-2018.246522/', 'January 17, 2018 at 7:16 AM PT'),
    ('2018-01-19-1', 'hotfix-notes-january-19-2018.246613/', 'January 19, 2018 at 11:53 AM PT'),
    ('2018-01-30-1', 'hotfix-notes-january-30-2018.246838/', 'January 30, 2018 at 2:41 PM PT'),
    ('2018-02-21-1', 'game-update-notes-february-21-2018.247316/', 'February 20, 2018 at 7:38 PM PT'),
    ('2018-02-23-1', 'hotfix-notes-february-23-2018.247417/', 'February 23, 2018 at 11:48 AM PT'),
    ('2018-03-14-1', 'game-update-notes-march-14-2018.247896/', 'March 14, 2018 at 10:42 AM PT'),
    ('2018-03-15-1', 'hotfix-notes-march-15-2018.248009/', 'March 16, 2018 at 1:29 PM PT'),
    ('2018-03-19-1', 'hotfix-notes-march-19-2018.248135/', 'March 20, 2018 at 11:45 AM PT'),
    ('2018-04-18-1', 'game-update-notes-april-18-2018.248650/', 'April 17, 2018 at 10:26 AM PT'),
    ('2018-04-20-1', 'hotfix-notes-april-20-2018.248830/', 'April 20, 2018 at 6:09 PM PT'),
    ('2018-05-16-1', 'game-update-notes-may-16-2018.249309/', 'May 16, 2018 at 9:07 AM PT'),
    ('2018-05-18-1', 'hotfix-notes-may-18-2018.249378/', 'May 18, 2018 at 3:27 PM PT'),
    ('2018-06-20-1', 'game-update-notes-june-20-2018.249930/', 'June 20, 2018 at 9:11 AM PT'),
    ('2018-07-18-1', 'game-update-notes-july-18-2018.250417/', 'July 18, 2018 at 6:30 AM PT'),
    ('2018-07-27-1', 'game-update-notes-july-27-2018.250629/', 'July 26, 2018 at 6:11 PM PT'),
    ('2018-08-15-1', 'game-update-notes-august-15-2018.250902/', 'August 15, 2018 at 6:30 AM PT'),
    ('2018-08-22-1', 'hotfix-notes-august-22-2018.251132/', 'August 22, 2018 at 2:47 PM PT'),
    ('2018-09-19-1', 'game-update-notes-september-19-2018.251483/', 'September 19, 2018 at 4:30 AM PT'),
    ('2018-10-24-1', 'game-update-notes-october-24-2018.252016/', 'October 24, 2018 at 6:00 AM PT'),
    ('2018-11-14-1', 'game-update-notes-november-14-2018.252644/', 'November 14, 2018 at 6:30 AM PT'),
    ('2018-11-28-1', 'game-update-notes-november-28-2018.252970/', 'November 28, 2018 at 8:38 AM PT'),
    ('2018-12-11-1', 'game-update-notes-december-11-2018.253191/', 'December 11, 2018 at 11:53 AM PT'),
    ('2018-12-13-1', 'game-update-notes-december-13-2018.253241/', 'December 13, 2018 at 10:00 AM PT'),
    ('2018-12-18-1', 'game-update-notes-december-18-2018.253358/', 'December 18, 2018 at 9:00 AM PT'),
]


def _apply(apps, forward):
    PatchSource = apps.get_model('patch', 'PatchSource')
    for slug, path, posted in THREADS:
        before, after = (OLD + path, ''), (NEW + path, posted)
        if not forward:
            before, after = after, before
        PatchSource.objects.filter(patch_message__slug=slug, name=NAME, url=before[0], posted=before[1]).update(
            url=after[0], posted=after[1])


def add_times(apps, schema_editor):
    _apply(apps, forward=True)


def remove_times(apps, schema_editor):
    _apply(apps, forward=False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0033_add_july_16_1999_test_server_patch'),
    ]

    operations = [
        migrations.RunPython(add_times, remove_times),
    ]
