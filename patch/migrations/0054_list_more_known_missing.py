"""
Add ten messages to the known missing list, found by comparing every section of the Project 1999 wiki's patch
pages and Dolalin's eq-archives with this archive:
- five that the site doesn't have: three Baldio pages the wiki quotes, Baldio's fuller August 23, 2000 message,
  and the Japanese-only April 16, 1999 Test Server update;
- five developer posts (questions and answers, letters, a forum post) that those collections give between the
  patch messages. Entry "Developer comments on enchanter spell changes, part 2" was already listed; its note now
  says it is a developer post too.
Undoing this removes the ten entries and restores that note.
"""
import datetime

from django.db import migrations

DEV = 'A developer post, not a patch message.'
ENTRIES = [
    {'date': datetime.date(1999, 4, 16), 'description': 'Test Server update (it says it applies only to the Test Server)',
     'source_name': 'jcss.net', 'source_url': 'http://web.archive.org/web/20010312012916/http://www3.jcss.net/~rpg/eqi/news/99-4-16.htm',
     'translated_from': 'Japanese',
     'note': 'The only copy found is in Japanese. The Project 1999 wiki gives a machine translation.'},
    {'date': datetime.date(2000, 8, 23), 'description': 'Fuller text of the August 23, 2000 message, opening with the postponed purge of level 1 characters',
     'source_name': 'Baldio', 'source_url': 'http://www.tski.co.jp/baldio/patch/20000823.html', 'translated_from': '',
     'note': "The site has the shorter text Allakhazam gives. The Project 1999 wiki quotes Baldio's page."},
    {'date': datetime.date(2001, 2, 21), 'description': 'A second message that day, opening with the Shralok Pack and the "Pending Lore" tag',
     'source_name': 'Baldio', 'source_url': 'http://www.tski.co.jp/baldio/patch/20010221b.html', 'translated_from': '',
     'note': "The Project 1999 wiki quotes Baldio's page. The site has the day's main patch message."},
    {'date': datetime.date(2001, 4, 17), 'description': 'A second patch that day, fixing the Red Scabbard, with changes to food',
     'source_name': 'Baldio', 'source_url': 'http://www.tski.co.jp/baldio/patch/20010417b.html', 'translated_from': '',
     'note': "The Project 1999 wiki quotes Baldio's page, headed \"April 17, 2001 (Later)\"."},
    {'date': datetime.date(2001, 10, 31), 'description': 'Patch notes headed "By the pricking of my thumbs"',
     'source_name': 'Baldio', 'source_url': 'http://www.tski.co.jp/baldio/patch/20011031.html', 'translated_from': '',
     'note': "The Project 1999 wiki quotes Baldio's page. The site's October 31, 2001 message is a different one."},
    {'date': datetime.date(1999, 11, 16), 'description': 'Developer questions and answers on the official EverQuest website (pets and experience, and more)',
     'source_name': 'Sony EverQuest website', 'source_url': 'http://web.archive.org/web/20000229195356fw_/http://everquest.station.sony.com/p_archmage991115.html',
     'translated_from': '',
     'note': DEV + ' The Project 1999 wiki has it, dated November 16, 1999; the page\'s address carries 991115.'},
    {'date': datetime.date(1999, 12, 7), 'description': 'A developer\'s post on the official EverQuest forum, as reposted on Usenet',
     'source_name': 'Usenet: alt.games.everquest',
     'source_url': 'https://groups.google.com/forum/#!searchin/alt.games.everquest/rubicite$20armor|sort:date/alt.games.everquest/cxEDqD40_do/sqXbyyrSCBoJ',
     'translated_from': '', 'note': DEV + ' The Project 1999 wiki has it.'},
    {'date': datetime.date(1999, 12, 22), 'description': 'Developer questions and answers on the official EverQuest website (spell fizzles, and more)',
     'source_name': 'Sony EverQuest website', 'source_url': 'http://web.archive.org/web/20000229195356fw_/http://everquest.station.sony.com/p_archmage991222.html',
     'translated_from': '', 'note': DEV + ' The Project 1999 wiki has it.'},
    {'date': datetime.date(2002, 3, 15), 'description': '"EverQuest Third Anniversary State of the Game part 2", on the official message boards',
     'source_name': 'Sony EverQuest message boards', 'source_url': 'http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000521.html',
     'translated_from': '', 'note': DEV + " Posted 03-15-2002 11:06 AM. Dolalin's eq-archives has it."},
    {'date': None, 'description': 'A developer\'s letter about pet upgrades, on Casters Realm',
     'source_name': 'eq.castersrealm.com', 'source_url': 'http://eq.castersrealm.com/viewarticle.asp?Article=4320',
     'translated_from': '', 'note': DEV + " Undated; Dolalin's eq-archives gives it after the May 10, 2002 message."},
]
ENTRY_29 = 'Developer comments on enchanter spell changes, part 2'
OLD_NOTE_29 = 'A Japanese copy is on jcss.net.'
NEW_NOTE_29 = DEV + ' A Japanese copy is on jcss.net.'


def add(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for entry in ENTRIES:
        KnownMissingMessage.objects.get_or_create(date=entry['date'], description=entry['description'], defaults=entry)
    KnownMissingMessage.objects.filter(description=ENTRY_29, note=OLD_NOTE_29).update(note=NEW_NOTE_29)


def remove(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    for entry in ENTRIES:
        KnownMissingMessage.objects.filter(date=entry['date'], description=entry['description']).delete()
    KnownMissingMessage.objects.filter(description=ENTRY_29, note=NEW_NOTE_29).update(note=OLD_NOTE_29)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0053_credit_the_earlier_copies'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
