"""
Credit eqtrade.com instead of Allakhazam for two 1999 messages it posted in 1999.

The Wayback Machine's earliest capture of allakhazam.com is April 7, 2000, its EverQuest site's pages from
May 2000 have no patch messages, and its patch history pages first appear in 2005, so eqtrade.com's posts are
the earliest copies known. For April 6, 1999 eqtrade.com has John Smedley's full post; the site's text is the
shorter version Allakhazam has.

The two sources swap places in each message's list. Undoing this swaps them back.
"""
import hashlib
import re

from django.db import migrations

EQTRADE = 'eqtrade.com'
ALLAKHAZAM = 'Allakhazam'

# slug: (fingerprint, eqtrade.com's URL, its note, Allakhazam's note)
SWAPS = {
    '1999-04-06-2': (
        '227a33bb656e', 'http://web.archive.org/web/20001205225700/http://www.eqtrade.com/cgi/news.pl?id=19',
        'The full post: it opens "Hello All, This morning at 3AM we put a new patch up" and numbers the '
        "highlights. The site's text is the shorter version Allakhazam has.",
        "Has the shorter version that is the site's text."),
    '1999-09-28-1': (
        'b933b8da9c63', 'http://web.archive.org/web/20001206000800/http://www.eqtrade.com/cgi/news.pl?id=2', '', ''),
}


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _swap(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    for slug, (fp, url, eqtrade_note, zam_note) in SWAPS.items():
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or fingerprint(message.body_plaintext) != fp:
            continue
        rows = PatchSource.objects.filter(patch_message=message)
        eqtrade = rows.filter(name=EQTRADE, url=url).first()
        zam = rows.filter(name=ALLAKHAZAM).order_by('position').first()
        # Forward, Allakhazam must be first; undoing, eqtrade.com must be.
        if eqtrade is None or zam is None or (zam if forward else eqtrade).position != 0:
            continue
        eqtrade.position, zam.position = zam.position, eqtrade.position
        for row, note in ((eqtrade, eqtrade_note), (zam, zam_note)):
            if forward and row.note == '':
                row.note = note
            elif not forward and row.note == note:
                row.note = ''
            row.save(update_fields=['position', 'note'])


def credit(apps, schema_editor):
    _swap(apps, forward=True)


def uncredit(apps, schema_editor):
    _swap(apps, forward=False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0030_list_other_copies'),
    ]

    operations = [
        migrations.RunPython(credit, uncredit),
    ]
