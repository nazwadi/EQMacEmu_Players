"""
Move the Rain of Fear game update notes from November 27 to November 28, 2012.

The forum post (Daybreak Games forums, "Game Update Notes: Rain of Fear") opens with the date line
"November 28, 2012". It was posted on November 27, 2012 at 2:41 PM PT, and patcheq heads its copy November 27,
the posting day. The site now dates it by the post's own date line, files it under Rain of Fear like the other
launch notes (Call of the Forsaken, The Darkened Sea), records patcheq's date as one given elsewhere, and
redirects the old address.

Only a row still holding what earlier migrations set is changed.
"""
import datetime
import hashlib
import re

from django.db import migrations

FINGERPRINT = 'f2fdd23df57a'
# (slug, title, header, date, number, expansion) before and after
BEFORE = ('2012-11-27-1', 'November 27, 2012', 'November 27, 2012',
          datetime.datetime(2012, 11, 27, tzinfo=datetime.timezone.utc), 1, 'voa')
AFTER = ('2012-11-28-1', 'November 28, 2012', 'November 28, 2012',
         datetime.datetime(2012, 11, 28, tzinfo=datetime.timezone.utc), 1, 'rof')

NOTES_BEFORE = (
    'EverQuest live patch archive, patches-2012-2.txt. That copy, from a source not yet known, opens: '
    '"EverQuest: Rain of Fear, EQ\'s 19th expansion, is all set to launch! As of this posting, servers are '
    'expected to be down until around 10:00 A.M. Pacific Time (1:00 P.M. Eastern Time). (We all know that could '
    'be +/- a few hours, of course.) In the meantime, you may want to check out some tips for getting started in '
    'Rain of Fear (with links to our posted guides) and read over the game update notes posted below here (these '
    'are taken from the patcher):"')
NOTES_AFTER = NOTES_BEFORE + (
    ' The forum post opens with the date line "November 28, 2012" and was posted on November 27, 2012 at 2:41 PM '
    'PT; the site dates it by the date line. patcheq heads its copy November 27, 2012.')

PATCHEQ_CLAIM = (datetime.date(2012, 11, 27), 'patcheq', '',
                 'patcheq heads it November 27, 2012, the day the forum thread was posted (2:41 PM PT). The post '
                 'itself opens with the date line "November 28, 2012".')


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _move(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    old, new = (BEFORE, AFTER) if forward else (AFTER, BEFORE)
    notes_old, notes_new = (NOTES_BEFORE, NOTES_AFTER) if forward else (NOTES_AFTER, NOTES_BEFORE)

    message = PatchMessage.objects.filter(slug=old[0], title=old[1], header=old[2], expansion=old[5]).first()
    if message is None or fingerprint(message.body_plaintext) != FINGERPRINT \
            or (message.source_notes or '') != notes_old \
            or PatchMessage.objects.filter(slug=new[0]).exists() \
            or PatchMessage.objects.filter(title=new[1]).exists():
        return
    message.slug, message.title, message.header, message.patch_date, message.patch_number_this_date, \
        message.expansion = new
    message.patch_year = new[3].year
    message.source_notes = notes_new
    message.save(update_fields=['slug', 'title', 'header', 'patch_date', 'patch_number_this_date', 'expansion',
                                'patch_year', 'source_notes'])
    # The address it leaves redirects to it; the address it returns to no longer does
    PatchSlugRedirect.objects.filter(old_slug=new[0]).delete()
    PatchSlugRedirect.objects.get_or_create(old_slug=old[0], defaults={'patch_message': message})

    date, source, url, note = PATCHEQ_CLAIM
    if forward:
        PatchDateClaim.objects.get_or_create(patch_message=message, claimed_date=date, source_name=source,
                                             defaults={'source_url': url, 'note': note})
    else:
        PatchDateClaim.objects.filter(patch_message=message, claimed_date=date, source_name=source,
                                      source_url=url, note=note).delete()


def forwards(apps, schema_editor):
    _move(apps, forward=True)


def backwards(apps, schema_editor):
    _move(apps, forward=False)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0041_notes_on_two_forum_messages'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
