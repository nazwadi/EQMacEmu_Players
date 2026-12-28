"""
Move John Smedley's update (filed April 27, 1999, then April 29) to April 28, 1999, and say why the archives'
dates for it and for the "Citizens of Norrath" message disagree.

The update says it was written at "7:30pm pst tonight", and eqtrade.com had posted its full text by 22:37 CST on
April 28, so it was written on April 27 or 28, not the 29th that Allakhazam (which has only its second half) and
the Project 1999 wiki give. patcheq heads it April 27. The site now uses April 28, the day of the earliest dated
copy; the notes say April 27 can't be ruled out. Its old addresses redirect to the new one.

The "Citizens of Norrath" message stays on April 28, 1999, but the Project 1999 wiki heads it "Server Update
4/27/99 7:30 pm", a line the site's copy doesn't have, so that date is recorded as one given elsewhere.

Only rows still holding what earlier migrations set are changed.
"""
import datetime
import hashlib
import re

from django.db import migrations

ALLAKHAZAM_1999 = 'https://everquest.allakhazam.com/history/patches-1999.html'
P99_WIKI = 'https://wiki.project1999.com/Patch_Notes'
EQTRADE_12 = 'http://web.archive.org/web/20001007140832/http://www.eqtrade.com/cgi/news.pl?id=12'

# The Smedley update: (fingerprint, slug, title, date, number) before and after.
SMEDLEY_FP = 'a87bc8207ced'
BEFORE = ('1999-04-29-2', 'April 29, 1999', datetime.datetime(1999, 4, 29, 19, 30, tzinfo=datetime.timezone.utc), 2)
AFTER = ('1999-04-28-2', 'April 28, 1999 (2)', datetime.datetime(1999, 4, 28, 19, 30, tzinfo=datetime.timezone.utc), 2)

NOTES_BY_0027 = (
    'Redated from April 27 to April 29, 1999, the date Allakhazam and the Project 1999 wiki give. Allakhazam '
    'has only the part from "Here\'s a summary" on. eqtrade.com posted the full text on April 28, 1999 at '
    '22:37 CST.')
NOTES = (
    "The archives disagree on this message's date. patcheq heads it April 27, 1999. Allakhazam, which has only "
    'the part from "Here\'s a summary" on, and the Project 1999 wiki give April 29. eqtrade.com posted the full '
    'text on April 28, 1999 at 22:37 CST, and the message says it was written at "7:30pm pst tonight", so it was '
    'written on April 27 or 28, not the 29th. The site uses April 28, the day of the earliest dated copy. April 27 '
    "can't be ruled out: the Project 1999 wiki heads the message reporting the same work \"Server Update 4/27/99 "
    '7:30 pm".')

# Dates given elsewhere for the Smedley update: (date, source, url, note).
PATCHEQ_CLAIM_BEFORE = (
    datetime.date(1999, 4, 27), 'patcheq', '',
    "patcheq's header for this message gives April 27. Allakhazam and Dolalin's eq-archives have the same text "
    'under April 29, and it reports the router upgrade that the April 28 message says was done that morning.')
PATCHEQ_CLAIM_NOTE = (
    'patcheq heads it April 27, 1999. The Project 1999 wiki heads the message reporting the same work "Server '
    'Update 4/27/99 7:30 pm".')
EQTRADE_CLAIM_BY_0027 = (
    datetime.date(1999, 4, 28), 'eqtrade.com', EQTRADE_12,
    'eqtrade.com posted it on April 28, 1999 at 22:37 CST. Smedley writes that he waited until "7:30pm pst '
    'tonight" to write it.')
NEW_CLAIMS = [
    (datetime.date(1999, 4, 29), 'Allakhazam', ALLAKHAZAM_1999,
     'Allakhazam has only the part from "Here\'s a summary" on, under April 29. eqtrade.com had posted the full '
     'text by 22:37 CST on April 28.'),
    (datetime.date(1999, 4, 29), 'Project 1999 wiki', P99_WIKI,
     'The wiki gives it under April 29 as a News Bit from John Smedley.'),
]

# The "Citizens of Norrath" message.
CITIZENS = ('1999-04-28-1', 'e7b3e7113ff5')
CITIZENS_NOTES = (
    'patcheq heads this message "April 28th, 1999", and eqtrade.com posted it on April 28, 1999 at 14:10 CST. '
    'The Project 1999 wiki heads it "Server Update 4/27/99 7:30 pm". The site keeps April 28 until the source of '
    "the wiki's line is known.")
CITIZENS_CLAIM = (
    datetime.date(1999, 4, 27), 'Project 1999 wiki', P99_WIKI,
    'The wiki heads it "Server Update 4/27/99 7:30 pm", a line the site\'s copy doesn\'t have; where the wiki got '
    "it isn't known.")


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _claims(PatchDateClaim, message, add, remove):
    for date, source, url, note in remove:
        PatchDateClaim.objects.filter(patch_message=message, claimed_date=date, source_name=source,
                                      source_url=url, note=note).delete()
    for date, source, url, note in add:
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name=source,
                                             defaults={'source_url': url, 'note': note})


def _swap(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    old, new = (BEFORE, AFTER) if forward else (AFTER, BEFORE)

    message = PatchMessage.objects.filter(slug=old[0], title=old[1]).first()
    if message is not None and fingerprint(message.body_plaintext) == SMEDLEY_FP \
            and not PatchMessage.objects.filter(slug=new[0]).exists() \
            and not PatchMessage.objects.filter(title=new[1]).exists():
        message.slug, message.title, message.patch_date, message.patch_number_this_date = new
        message.patch_year = new[2].year
        notes_old, notes_new = (NOTES_BY_0027, NOTES) if forward else (NOTES, NOTES_BY_0027)
        if (message.source_notes or '') == notes_old:
            message.source_notes = notes_new
        message.save(update_fields=['slug', 'title', 'patch_date', 'patch_number_this_date', 'patch_year',
                                    'source_notes'])
        # The address it leaves redirects to it; the address it returns to no longer does.
        PatchSlugRedirect.objects.filter(old_slug=new[0]).delete()
        PatchSlugRedirect.objects.get_or_create(old_slug=old[0], defaults={'patch_message': message})

        patcheq_new = (*PATCHEQ_CLAIM_BEFORE[:3], PATCHEQ_CLAIM_NOTE)
        if forward:
            _claims(PatchDateClaim, message, add=[patcheq_new] + NEW_CLAIMS,
                    remove=[PATCHEQ_CLAIM_BEFORE, EQTRADE_CLAIM_BY_0027])
        else:
            _claims(PatchDateClaim, message, add=[PATCHEQ_CLAIM_BEFORE, EQTRADE_CLAIM_BY_0027],
                    remove=[patcheq_new] + NEW_CLAIMS)

    slug, fp = CITIZENS
    citizens = PatchMessage.objects.filter(slug=slug).first()
    if citizens is not None and fingerprint(citizens.body_plaintext) == fp:
        notes_old, notes_new = ('', CITIZENS_NOTES) if forward else (CITIZENS_NOTES, '')
        if (citizens.source_notes or '') == notes_old:
            citizens.source_notes = notes_new
            citizens.save(update_fields=['source_notes'])
        if forward:
            _claims(PatchDateClaim, citizens, add=[CITIZENS_CLAIM], remove=[])
        else:
            _claims(PatchDateClaim, citizens, add=[], remove=[CITIZENS_CLAIM])


def redate(apps, schema_editor):
    _swap(apps, forward=True)


def undo(apps, schema_editor):
    _swap(apps, forward=False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0027_eqtrade_and_wiki_sources'),
    ]

    operations = [
        migrations.RunPython(redate, undo),
    ]
