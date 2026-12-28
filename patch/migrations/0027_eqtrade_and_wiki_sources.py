"""
Record sources the Project 1999 wiki's Patch Notes page gives, and the eqtrade.com news pages they lead to.

The wiki cites eqtrade.com's news archive (www.eqtrade.com/cgi/news.pl?id=N, in the Wayback Machine) for several
April and May 1999 messages. That archive runs from March 30 to October 18, 1999, and it has the full English
text of 15 messages that had no source or credited only Dolalin's eq-archives. Each post there carries the day
and time eqtrade.com posted it (in CST). The posting days agree with the site's dates, except the John Smedley
update the site has as April 29, 1999: eqtrade.com posted it on April 28, so that date is recorded as one given
elsewhere.

The wiki also names Baldio for April 28, 2000 and the official EverQuest site for the January 14, 2001 letter, and
eqtrade.com has the April 20, 1999 Smedley post, which isn't on the site yet.

Only rows still holding what they held before this migration are changed.
"""
import datetime
import hashlib
import re

from django.db import migrations

OLD_IMPORT = 'Combined EverQuest live server patch archive, 1999–2010'
DOLALIN = "Dolalin's eq-archives"
DOLALIN_URL = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt'


def eqtrade(timestamp, page):
    return f'http://web.archive.org/web/{timestamp}/http://www.eqtrade.com/cgi/news.pl?id={page}'


EQTRADE = 'eqtrade.com'
BALDIO = 'Baldio'

REDATED_NOTE = (
    OLD_IMPORT + ' Redated from April 27 to April 29, 1999: Allakhazam and the Project 1999 wiki date it April 29, '
    'and it reports the router upgrade that the April 28 message says was done that morning.')

# address: (text fingerprint, (source, url, notes) before, (source, url, notes) after)
SOURCES = {
    '1999-04-06-1': ('0dedbd297195', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001007194710', 20),
        "The Project 1999 wiki's Patch Notes page also cites a Japanese copy on jcss.net.")),
    '1999-04-12-1': ('a18d9d82e4b7', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001205214700', 17),
        "The Project 1999 wiki's Patch Notes page also cites a Japanese copy on big.or.jp.")),
    '1999-04-14-1': ('a3afffebdd07', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001205214700', 17), '')),
    '1999-04-15-1': ('9691b7f5349f', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001205214700', 16), '')),
    '1999-04-28-1': ('e7b3e7113ff5', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001205192400', 13), '')),
    '1999-04-29-1': ('f81db9a33d77', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001007140832', 12), '')),
    '1999-04-29-2': ('a87bc8207ced', (DOLALIN, DOLALIN_URL, REDATED_NOTE), (EQTRADE, eqtrade('20001007140832', 12),
        'Redated from April 27 to April 29, 1999, the date Allakhazam and the Project 1999 wiki give. Allakhazam '
        'has only the part from "Here\'s a summary" on. eqtrade.com posted the full text on April 28, 1999 at '
        '22:37 CST.')),
    '1999-05-03-1': ('6f4964d92597', (DOLALIN, DOLALIN_URL, ''), (EQTRADE, eqtrade('20001007140832', 12),
        "The Project 1999 wiki's Patch Notes page also cites a Japanese copy on jcss.net.")),
    '1999-05-04-1': ('79b6fd2f330e', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001007140832', 12), '')),
    '1999-06-25-1': ('1889441f69f9', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001206030200', 6), '')),
    '1999-07-22-1': ('24d937876f14', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001206022800', 5), '')),
    '1999-07-31-1': ('6352010fa61a', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001206022800', 5),
        'eqtrade.com posted it as two posts on July 31, 1999: the Tallon Zek update, then the Customer Service '
        'notice.')),
    '1999-09-24-1': ('a4a5cf13f517', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001206011700', 3),
        'eqtrade.com posted this text on September 24, 1999, under the title "Test Server News".')),
    '1999-09-26-1': ('9a6d823c71ec', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001206000800', 2), '')),
    '1999-10-14-1': ('b8700985abb2', ('', '', OLD_IMPORT), (EQTRADE, eqtrade('20001205163300', 1), '')),
    '2000-04-28-1': ('9780da815db0', (DOLALIN, DOLALIN_URL, ''), (BALDIO,
        'http://www.tski.co.jp/baldio/patch/20000428.html', '')),
}

# address: (claimed date, source, url, note)
DATE_CLAIMS = {
    '1999-04-29-2': (datetime.date(1999, 4, 28), EQTRADE, eqtrade('20001007140832', 12),
                     'eqtrade.com posted it on April 28, 1999 at 22:37 CST. Smedley writes that he waited until '
                     '"7:30pm pst tonight" to write it.'),
}

# (date, description): ((source, url, note) before, (source, url, note) after)
KNOWN_MISSING = {
    (datetime.date(1999, 4, 20), 'Post by John Smedley about a corpse bug'): (
        (DOLALIN, DOLALIN_URL, ''),
        (EQTRADE, eqtrade('20001007161716', 15), 'eqtrade.com posted it on April 20, 1999 at 23:19 CST.')),
    (datetime.date(2001, 1, 14), 'Letter to players ("Hello all")'): (
        (DOLALIN, DOLALIN_URL, ''),
        ('Sony EverQuest website',
         'https://web.archive.org/web/20010124043300/http://everquest.station.sony.com/news/letter.shtml',
         "The Project 1999 wiki's Patch Notes page gives this copy of the letter on the official site.")),
}


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _swap(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')

    for slug, (fp, before, after) in SOURCES.items():
        old, new = (before, after) if forward else (after, before)
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or fingerprint(message.body_plaintext) != fp:
            continue
        if (message.source_name, message.source_url) != old[:2]:
            continue
        message.source_name, message.source_url = new[:2]
        if (message.source_notes or '') == old[2]:
            message.source_notes = new[2]
        message.save(update_fields=['source_name', 'source_url', 'source_notes'])

    for slug, (date, source, url, note) in DATE_CLAIMS.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None:
            continue
        if forward:
            PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name=source,
                                                 defaults={'source_url': url, 'note': note})
        else:
            PatchDateClaim.objects.filter(patch_message=message, claimed_date=date, source_name=source,
                                          source_url=url, note=note).delete()

    for (date, description), (before, after) in KNOWN_MISSING.items():
        old, new = (before, after) if forward else (after, before)
        for entry in KnownMissingMessage.objects.filter(date=date, description=description,
                                                        source_name=old[0], source_url=old[1]):
            entry.source_name, entry.source_url = new[:2]
            if (entry.note or '') == old[2]:
                entry.note = new[2]
            entry.save(update_fields=['source_name', 'source_url', 'note'])


def record(apps, schema_editor):
    _swap(apps, forward=True)


def unrecord(apps, schema_editor):
    _swap(apps, forward=False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0026_beta_and_launch_day_sources'),
    ]

    operations = [
        migrations.RunPython(record, unrecord),
    ]
