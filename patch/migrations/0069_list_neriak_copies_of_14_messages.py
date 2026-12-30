"""
List neriak.com's copies of 14 messages, from the "General Everquest News" section of Neriak.COM, an EverQuest fan
site, as the Internet Archive saved it from June 2000 to December 2001 (the saved pages are in sources/NERIAK.COM).

Each copy gives the time Neriak.COM posted it, with no time zone, and most give the official message's own heading
line (such as "September 19th, 7:00am"), which the note quotes; the note also says where the wording differs. The
copy is listed after the credited source; the credit doesn't change here. The source gets a description for the
sources page.

Only messages whose credited source is still the one named here, and that don't list neriak.com yet, are changed.
Undoing this removes the copies and the description.
"""
from django.db import migrations

NAME = 'neriak.com'
URL = 'http://www.neriak.com/cgi-bin/cgiwrap/pazuzu/powernews.cgi?General+Everquest+News'
DESCRIPTION = ('The "General Everquest News" section of Neriak.COM, an EverQuest fan site, as the Internet Archive '
               'saved it in 2000 and 2001. Each post gives the day and time it was posted, with no time zone.')
# slug: (credited source, posted, note)
COPIES = {
    '2000-05-25-1': ('Allakhazam', 'May 25, 2000 at 6:12 PM',
                     'Headed "May 25th, 8:00am". Has "Cabilis" where this text has "Cabalis", and "it has received" for "it received".'),
    '2000-06-06-1': ('Allakhazam', 'June 6, 2000 at 12:32 PM',
                     'Opens "Source: Everquest Patch Message." in place of the heading "*Patch Day*", and lacks the closing list "Updates Not Included in This Patch Message".'),
    '2000-09-19-1': ('Allakhazam', 'September 19, 2000 at 10:54 AM',
                     'Headed "September 19th, 7:00am".'),
    '2000-09-28-1': ('Allakhazam', 'September 28, 2000 at 11:18 AM',
                     'Headed "September 28th, 7:00am".'),
    '2000-10-03-1': ('Allakhazam', 'October 3, 2000 at 10:59 AM',
                     'Headed "October 3rd, 4:00pm".'),
    '2000-11-15-1': ('Allakhazam', 'November 15, 2000 at 12:04 PM',
                     'Headed "November 15th, 3:00am".'),
    '2000-11-21-1': ('Baldio', 'November 21, 2000 at 12:06 PM',
                     'Headed "November 21st, 3:00am".'),
    '2000-11-29-1': ('Baldio', 'November 29, 2000 at 12:20 PM',
                     'Headed "November 29th, 3:00am".'),
    '2000-12-19-1': ('Baldio', 'December 19, 2000 at 6:22 AM',
                     'Headed "December 19th, 3:00am".'),
    '2001-01-09-1': ('Allakhazam', 'January 10, 2001 at 9:30 AM',
                     'Headed "January 9th, 3:00am".'),
    '2001-03-06-1': ('Allakhazam', 'March 6, 2001 at 11:47 AM',
                     'Headed "March 6th, 3:00am", with an announcement of the April 2001 Fan Faire, "*The Fan Faire comes home!*", before the patch notes.'),
    '2001-03-14-1': ('Allakhazam', 'March 14, 2001 at 12:49 PM',
                     'Headed "March 14th, 3:00am".'),
    '2001-05-30-1': ('Allakhazam', 'May 30, 2001 at 10:57 AM',
                     'Opens with its own line about waiting out the 13-hour patch, and lacks the "Important Reminder" about corpses.'),
    '2001-06-27-1': ('Allakhazam', 'June 27, 2001 at 10:27 AM',
                     'Headed "June 27th, 3:00 am".'),
}


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    SourceProfile.objects.get_or_create(name=NAME, defaults={'description': DESCRIPTION, 'home_url': ''})
    for slug, (credited, posted, note) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or message.sources.filter(name=NAME).exists():
            continue
        first = message.sources.order_by('position').first()
        if first is None or first.name != credited:
            continue
        for source in message.sources.filter(position__gte=1).order_by('-position'):
            source.position += 1
            source.save(update_fields=['position'])
        PatchSource.objects.create(patch_message=message, position=1, name=NAME, url=URL, posted=posted, note=note)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    for slug, (credited, posted, note) in COPIES.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        copy = message.sources.filter(name=NAME, position=1, posted=posted, note=note).first()
        if copy is None:
            continue
        copy.delete()
        for source in message.sources.filter(position__gte=2).order_by('position'):
            source.position -= 1
            source.save(update_fields=['position'])
    SourceProfile.objects.filter(name=NAME, description=DESCRIPTION).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0068_tag_four_baldio_messages_with_the_tagger'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
