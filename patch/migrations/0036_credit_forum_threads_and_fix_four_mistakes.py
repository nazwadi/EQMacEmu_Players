"""
Credit the Daybreak Games forums for 91 messages that had no source, and fix four mistakes.

Each of the 91 was compared, line by line, with the first post of its thread on the EverQuest forums
("Game Update Notes (Live)"), saved 2026-12-28. The notes are the same; where the site's text differs (most
often an introduction from whoever copied the notes), the source's note says how. The posting time is when
the thread was started, in US Pacific time.

The fixes, also checked against the saved threads:
- 2018-12-11-2, the hotfix of December 11, 2018, linked to that day's game update thread. It now links to the
  hotfix thread, whose post is the same text, with that thread's posting time.
- 2012-11-30-1 and 2021-07-26-1 are hotfixes: their threads are "Hotfix Notes" with the same text.
- On 1999-04-28-2, the Allakhazam and Dolalin copies were noted as having the part from "Here's a summary"
  on; they stop at "help correct it."

Only messages whose text is unchanged are touched, and only rows still as they were. Undoing this puts back
exactly what it changed.
"""
import hashlib
import re

from django.db import migrations

NAME = 'Daybreak Games forums'
FORUM = 'https://forums.everquest.com/index.php?threads/'

# slug, fingerprint of the site's text, the thread's path after FORUM, when it was posted, note
CREDITS = [
    ('2012-10-16-1', '3514cbde2540', 'game-update-notes-10-16-12.533/', 'October 15, 2012 at 5:17 PM PT',
     "The site's text opens with an introduction that isn't in the forum post. The forum post has more: its Mercenaries, Progression Servers and Miscellaneous sections."),
    ('2012-11-07-1', 'f35199aabaeb', 'game-update-notes-11-07-12.1239/', 'November 7, 2012 at 9:28 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2012-11-27-1', 'b67313681f03', 'game-update-notes-rain-of-fear.1785/', 'November 27, 2012 at 2:41 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2012-11-30-1', '0c37d3e2ed31', 'hotfix-notes-11-30-12.1927/', 'November 30, 2012 at 10:04 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2012-12-12-1', 'b75ef3974e50', 'game-update-notes-12-12-12.2271/', 'December 12, 2012 at 10:21 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-01-16-1', 'e5a364c08e73', 'game-update-notes-01-16-13.3141/', 'January 16, 2013 at 8:03 AM PT',
     "The site's text opens with an introduction that isn't in the forum post. The forum post words one line a little differently."),
    ('2013-02-13-1', 'eb17be8d7f9b', 'game-update-notes-february-13-2013.3819/', 'February 13, 2013 at 10:21 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-02-14-1', '198b4ed0473d', 'emergency-patch-notes-february-14-2013.3842/', 'February 13, 2013 at 6:40 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-03-13-1', '3451094cec86', 'game-update-notes-march-13-2013.4463/', 'March 12, 2013 at 6:09 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-03-27-1', 'b1a2c719c60e', 'game-update-notes-march-27-2013.5140/', 'March 27, 2013 at 8:13 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-04-17-1', '37015c4556f5', 'game-update-notes-shadow-of-fear-april-17-2013.199419/', 'April 16, 2013 at 5:40 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-04-24-1', '752f372fb089', 'game-update-notes-wednesday-april-24-2013.199725/', 'April 24, 2013 at 12:27 PM PT',
     "The site's text opens with an introduction that isn't in the forum post. The forum post, edited later that day, has one more line, about the Dispelling the Shadows raid."),
    ('2013-05-14-1', 'e6ffbc5c47d9', 'soe-game-update-notes-tuesday-may-14-2013.200199/', 'May 13, 2013 at 4:45 PM PT',
     'The site\'s text opens with an introduction that isn\'t in the forum post. The site\'s text also has the line "Fixed Ghostrider\'s Bridle.", which the forum post doesn\'t.'),
    ('2013-06-19-1', 'e89a4ca0ffcb', 'game-update-notes-wednesday-june-19-2013.200944/', 'June 19, 2013 at 5:59 PM PT',
     'The site\'s text opens with an introduction that isn\'t in the forum post. The site\'s text also adds "(AKA Eryslai, the Kingdom of Wind)" to one line.'),
    ('2013-07-16-1', '72b477097557', 'game-update-notes-heart-of-fear-july-16-2013.201637/', 'July 16, 2013 at 6:05 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-08-21-1', '18b2743d93c2', 'game-update-notes-wednesday-august-21-2013.202621/', 'August 21, 2013 at 10:14 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-09-18-1', 'de4dc9aaf7ef', 'game-update-notes-wednesday-september-18-2013.203475/', 'September 17, 2013 at 6:09 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-10-08-1', 'd6e626e09dcf', 'game-update-notes-october-8-2013.204181/', 'October 9, 2013 at 4:41 PM PT',
     "The site's text opens with an introduction that isn't in the forum post. So is its note about server times. The forum post has one more line, about healer mercenaries, and spells Cabilis correctly."),
    ('2013-10-10-1', 'eae4edd4948f', 'game-update-notes-october-10-2013.204184/', 'October 9, 2013 at 5:10 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2013-11-06-1', '9715ee5d0366', 'game-update-notes-november-6-2013.204947/', 'November 5, 2013 at 4:27 PM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2014-01-28-1', '2eeaac6dcb42', 'game-update-notes-january-28-2014.207128/', 'January 28, 2014 at 7:50 AM PT',
     "The site's text opens with an introduction that isn't in the forum post."),
    ('2015-05-28-1', 'f0f8a9935edd', 'game-update-notes-may-28-2015.222685/', 'May 27, 2015 at 11:38 PM PT',
     "The site's text opens with this thread's old address."),
    ('2015-06-17-1', '98fe1570eacb', 'game-update-notes-june-17-2015.223797/', 'June 16, 2015 at 5:30 PM PT',
     ''),
    ('2019-01-16-1', '7f0098b3f2a2', 'game-update-notes-january-16-2019.253804/', 'January 16, 2019 at 6:00 AM PT',
     ''),
    ('2019-02-20-1', '866e84c44d61', 'game-update-notes-february-20-2019.254794/', 'February 19, 2019 at 5:00 PM PT',
     ''),
    ('2019-02-27-1', '52ff44b4664d', 'hotfix-notes-february-27-2019.255183/', 'February 27, 2019 at 6:13 PM PT',
     ''),
    ('2019-03-13-1', '219480cee936', 'game-update-notes-march-13-2019.255574/', 'March 13, 2019 at 5:14 AM PT',
     ''),
    ('2019-03-15-1', '45e2dc219ad4', 'hotfix-notes-march-15-2019.255743/', 'March 15, 2019 at 2:57 PM PT',
     ''),
    ('2019-03-19-1', '2729cdf3d1d2', 'hotfix-notes-march-19-2019.256332/', 'March 19, 2019 at 10:13 AM PT',
     ''),
    ('2019-03-28-1', '744fee49f6eb', 'hotfix-notes-march-28-2019.256643/', 'March 28, 2019 at 11:47 AM PT',
     ''),
    ('2019-04-01-1', '3770f3c5184e', 'hotfix-notes-april-1-2019.256692/', 'March 29, 2019 at 6:19 PM PT',
     ''),
    ('2019-04-17-1', '54029ab8f55b', 'game-update-notes-april-17-2019.257154/', 'April 15, 2019 at 7:29 PM PT',
     ''),
    ('2019-04-19-1', '6084b599f49b', 'hotfix-notes-april-19-2019.257249/', 'April 18, 2019 at 5:44 PM PT',
     ''),
    ('2019-04-23-1', '95a3746c6752', 'hotfix-notes-april-23-2019.257381/', 'April 23, 2019 at 1:50 PM PT',
     ''),
    ('2019-05-03-1', '56aefd59fe55', 'hotfix-notes-may-03-2019.257577/', 'May 3, 2019 at 10:29 AM PT',
     ''),
    ('2019-05-15-1', '578eb1eb9a11', 'game-update-notes-may-15-2019.257785/', 'May 15, 2019 at 6:12 AM PT',
     ''),
    ('2019-06-19-1', '4c6a84721aba', 'game-update-notes-june-19-2019.258372/', 'June 19, 2019 at 6:01 AM PT',
     ''),
    ('2019-06-21-1', '1d04ffb4afba', 'hotfix-notes-june-21-2019.258436/', 'June 21, 2019 at 6:45 PM PT',
     ''),
    ('2019-06-28-1', '310a6e5c6181', 'hotfix-notes-june-28-2019.258524/', 'June 28, 2019 at 2:13 PM PT',
     ''),
    ('2019-07-17-1', '8ce1b36339b2', 'game-update-notes-july-17-2019.258796/', 'July 17, 2019 at 6:31 AM PT',
     ''),
    ('2019-08-21-1', 'd3ab67a02bf5', 'game-update-notes-august-21-2019.259201/', 'August 21, 2019 at 10:31 AM PT',
     ''),
    ('2019-08-26-1', '41c818c964e1', 'hotfix-notes-august-26-2019.259277/', 'August 26, 2019 at 5:27 PM PT',
     ''),
    ('2019-09-18-1', '9989dd7ea1e9', 'game-update-notes-september-18-2019.259523/', 'September 16, 2019 at 4:05 PM PT',
     ''),
    ('2019-10-16-1', 'e2774164996e', 'game-update-notes-october-16-2019.259886/', 'October 14, 2019 at 5:17 PM PT',
     ''),
    ('2019-11-20-1', 'd03dfaa7c42c', 'game-update-notes-november-20-2019.260860/', 'November 18, 2019 at 7:32 PM PT',
     ''),
    ('2019-12-18-1', '749b8ced7e81', 'game-update-notes-december-18-2019.261510/', 'December 18, 2019 at 9:20 AM PT',
     ''),
    ('2019-12-20-1', '2507673c3ed3', 'game-update-notes-december-20-2019.261642/', 'December 20, 2019 at 6:12 AM PT',
     ''),
    ('2020-01-15-1', '872798003a48', 'game-update-notes-january-15-2020.262328/', 'January 13, 2020 at 6:19 PM PT',
     ''),
    ('2020-02-11-1', '7a9e48829260', 'game-update-notes-february-11-2020.263070/', 'February 10, 2020 at 6:26 PM PT',
     ''),
    ('2020-02-14-1', '68682f88c34b', 'game-update-notes-february-14-2020.263188/', 'February 13, 2020 at 6:46 PM PT',
     ''),
    ('2020-03-11-1', 'cf91a14818b2', 'game-update-notes-march-11-2020.263793/', 'March 10, 2020 at 12:01 PM PT',
     ''),
    ('2020-03-12-1', 'f066b1e5c1b7', 'hotfix-notes-march-12-2020.263892/', 'March 12, 2020 at 4:53 PM PT',
     ''),
    ('2020-03-18-1', '21cf02904bcb', 'game-update-notes-march-18-2020.264089/', 'March 18, 2020 at 8:12 AM PT',
     ''),
    ('2020-03-19-1', 'd09edbd9175b', 'hotfix-notes-march-19-2020.264148/', 'March 18, 2020 at 8:54 PM PT',
     ''),
    ('2020-04-15-1', '0a583f515f3e', 'game-update-notes-april-15-2020.264908/', 'April 15, 2020 at 10:14 AM PT',
     ''),
    ('2020-04-22-1', '91f3f1661e48', 'hotfix-notes-april-22-2020.265375/', 'April 22, 2020 at 10:24 AM PT',
     ''),
    ('2020-05-20-1', 'a4445efcee02', 'game-update-notes-may-20-2020.266342/', 'May 18, 2020 at 7:52 PM PT',
     ''),
    ('2020-05-26-1', '00a5cfa01ab9', 'hotfix-notes-may-26-2020.266803/', 'May 26, 2020 at 6:39 PM PT',
     ''),
    ('2020-06-17-1', 'aab44cb0ff7b', 'game-update-notes-june-17-2020.268216/', 'June 17, 2020 at 7:12 AM PT',
     ''),
    ('2020-07-15-1', '111cc7e6037a', 'game-update-notes-july-15-2020.269028/', 'July 13, 2020 at 6:06 PM PT',
     ''),
    ('2020-08-19-1', '80b5c4d82dea', 'game-update-notes-august-19-2020.269636/', 'August 17, 2020 at 4:46 PM PT',
     ''),
    ('2020-09-16-1', '90ecd94f4acc', 'game-update-notes-september-16-2020.270243/', 'September 16, 2020 at 6:38 AM PT',
     ''),
    ('2020-10-21-1', '1be71258ae16', 'game-update-notes-october-21-2020.270795/', 'October 19, 2020 at 7:27 PM PT',
     ''),
    ('2020-11-18-1', 'ea7dd41a59d7', 'game-update-notes-november-18-2020.271611/', 'November 16, 2020 at 4:24 PM PT',
     ''),
    ('2020-12-08-1', 'ce6655962654', 'game-update-notes-december-8-2020.272096/', 'December 8, 2020 at 8:34 AM PT',
     ''),
    ('2020-12-10-1', '85b876c7ba1d', 'hotfix-notes-december-10-2020.272254/', 'December 10, 2020 at 11:09 PM PT',
     ''),
    ('2021-01-20-1', '1a87dd234423', 'game-update-notes-january-20-2021.272929/', 'January 19, 2021 at 2:59 PM PT',
     ''),
    ('2021-02-17-1', '8092edb4c404', 'game-update-notes-february-17-2021.273425/', 'February 16, 2021 at 11:53 AM PT',
     ''),
    ('2021-03-10-1', '961a8c6f2a3f', 'game-update-notes-march-10-2021.273822/', 'March 10, 2021 at 9:03 AM PT',
     ''),
    ('2021-03-16-1', 'b5112cf63765', 'hotfix-notes-march-16-2021.273961/', 'March 16, 2021 at 10:53 AM PT',
     ''),
    ('2021-03-18-1', '257c9ea51bcb', 'hotfix-notes-march-18-2021.274028/', 'March 18, 2021 at 5:21 PM PT',
     ''),
    ('2021-04-21-1', 'e9b7a6f439bd', 'game-update-notes-april-21-2021.274504/', 'April 21, 2021 at 12:17 AM PT',
     ''),
    ('2021-04-26-1', 'b1b2a520dc47', 'hotfix-notes-april-26-2021.274660/', 'April 26, 2021 at 3:45 PM PT',
     ''),
    ('2021-05-19-1', '079b1b51fe4c', 'game-update-notes-may-19-2021.275180/', 'May 19, 2021 at 6:35 AM PT',
     ''),
    ('2021-05-27-1', 'd62d68cb24a9', 'hotfix-notes-may-27-2021.275500/', 'May 27, 2021 at 3:56 PM PT',
     ''),
    ('2021-06-16-1', 'b76dedba4919', 'game-update-notes-june-16-2021.275946/', 'June 14, 2021 at 5:12 PM PT',
     ''),
    ('2021-07-21-1', '4940f2be1ab5', 'game-update-notes-july-21-2021.276534/', 'July 21, 2021 at 12:51 PM PT',
     ''),
    ('2021-07-26-1', 'b0aec7e05e08', 'hotfix-notes-july-26-2021.276667/', 'July 26, 2021 at 3:30 PM PT',
     ''),
    ('2021-08-18-1', '8bc281fba940', 'game-update-notes-august-18-2021.276960/', 'August 17, 2021 at 5:49 PM PT',
     ''),
    ('2021-09-15-1', 'ebf4acb9103e', 'game-update-notes-september-15-2021.277424/', 'September 13, 2021 at 4:58 PM PT',
     ''),
    ('2021-09-15-2', 'dd815be4ddae', 'hotfix-notes-september-15-2021.277487/', 'September 15, 2021 at 10:17 PM PT',
     ''),
    ('2021-09-22-1', '9b8863014320', 'hotfix-notes-september-22-2021.277604/', 'September 22, 2021 at 8:53 AM PT',
     ''),
    ('2021-10-20-1', '6537e78efbec', 'game-update-notes-october-20-2021.278181/', 'October 20, 2021 at 6:34 AM PT',
     ''),
    ('2021-10-21-1', '791f223a5a21', 'hotfix-notes-october-21-2021.278252/', 'October 21, 2021 at 7:32 PM PT',
     ''),
    ('2021-10-28-1', 'b82099134232', 'hotfix-notes-october-28-2021.278405/', 'October 28, 2021 at 9:59 AM PT',
     ''),
    ('2021-11-17-1', '144ecfd8510b', 'game-update-notes-november-17-2021.278806/', 'November 15, 2021 at 10:05 AM PT',
     ''),
    ('2021-12-07-1', '14f07d531b39', 'game-update-notes-december-7-2021.279403/', 'December 7, 2021 at 10:34 AM PT',
     ''),
    ('2021-12-09-1', '7591c9665cf1', 'hotfix-notes-december-9-2021.279545/', 'December 9, 2021 at 12:48 PM PT',
     ''),
    ('2022-01-05-1', '3e8ce8b1f1bc', 'hotfix-notes-january-5-2022.280182/', 'January 5, 2022 at 2:03 PM PT',
     ''),
    ('2022-01-19-1', '3a768df2823c', 'game-update-notes-january-19-2022.280388/', 'January 18, 2022 at 7:20 PM PT',
     ''),
    ('2022-02-15-1', '8d536b93c515', 'game-update-notes-february-15-2022.280935/', 'February 14, 2022 at 11:17 AM PT',
     ''),
]

# 2018-12-11-2: the old link, the new one and its posting time
LINK_FIX = ('2018-12-11-2', 'https://forums.daybreakgames.com/eq/index.php?threads/game-update-notes-december-11-2018.253191/',
            FORUM + 'hotfix-notes-december-11-2018.253200/', 'December 11, 2018 at 2:34 PM PT')

TO_HOTFIX = ['2012-11-30-1', '2021-07-26-1']

PART_OLD = 'Has only the part from "Here\'s a summary" on.'
PART_NEW = 'Has only the part from "Here\'s a summary" to "help correct it."'
NOTE_FIX = ('1999-04-28-2', ('Allakhazam', "Dolalin's eq-archives"))


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _unchanged(PatchMessage):
    wanted = {slug: fp for slug, fp, *_ in CREDITS}
    return {m.slug: m for m in PatchMessage.objects.filter(slug__in=wanted) if fingerprint(m.body_plaintext) == wanted[m.slug]}


def forward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    messages = _unchanged(PatchMessage)
    new = []
    for slug, fp, path, posted, note in CREDITS:
        message = messages.get(slug)
        if message is None or PatchSource.objects.filter(patch_message=message).exists():
            continue
        new.append(PatchSource(patch_message=message, position=0, name=NAME, url=FORUM + path, posted=posted, note=note))
    PatchSource.objects.bulk_create(new)

    slug, old_url, new_url, posted = LINK_FIX
    PatchSource.objects.filter(patch_message__slug=slug, name=NAME, url=old_url, posted='').update(url=new_url, posted=posted)
    PatchMessage.objects.filter(slug__in=TO_HOTFIX, patch_type='patch').update(patch_type='hotfix')
    slug, names = NOTE_FIX
    PatchSource.objects.filter(patch_message__slug=slug, name__in=names, note=PART_OLD).update(note=PART_NEW)


def backward(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    messages = _unchanged(PatchMessage)
    for slug, fp, path, posted, note in CREDITS:
        if slug in messages:
            PatchSource.objects.filter(patch_message=messages[slug], position=0, name=NAME, url=FORUM + path,
                                       posted=posted, note=note).delete()
    slug, old_url, new_url, posted = LINK_FIX
    PatchSource.objects.filter(patch_message__slug=slug, name=NAME, url=new_url, posted=posted).update(url=old_url, posted='')
    PatchMessage.objects.filter(slug__in=TO_HOTFIX, patch_type='hotfix').update(patch_type='patch')
    slug, names = NOTE_FIX
    PatchSource.objects.filter(patch_message__slug=slug, name__in=names, note=PART_NEW).update(note=PART_OLD)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0035_list_takp_wiki_copies'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
