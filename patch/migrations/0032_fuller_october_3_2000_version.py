"""
Add Baldio's fuller copy of the October 3, 2000 message as another version of it.

The site's October 3, 2000 message is Allakhazam's copy, which has only the first paragraph. Baldio's page,
and the Project 1999 wiki, which took it from Baldio, also have a Guide Program notice and the server split to
Drinal. The fuller copy becomes 2000-10-03-2, linked to the first as another version, so each page links to the
other. Undoing this removes it.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
OCT3 = CR.join([
    "Today's patch consisted mostly of server-side changes, additions, and fixes regarding NPCs and quests. The only item of public note is that the Ragebringer can no longer be equipped in the ranged slot. A data entry error caused it to be initially allowed it to be equipped in that slot.",
    '',
    'Guide Program:',
    '',
    'Looking for a Challenge?',
    'Would you like to dedicate some time each week to helping your fellow players?',
    'Have you ever wondered how you might better serve the gods of Norrath?',
    'If you can picture yourself spending about six hours per week walking through the moonlit deserts of Southern Ro, basking in the saunas of Lavastorm, and working as a team to make Norrath safer and more enjoyable for all, then...',
    '',
    'Please point your browsers to: http://guideapp.everquest.com',
    '',
    'Fill out the Guide Application today! The EverQuest Guide Program might be the new challenge you seek, or the new adventure you never imagined.',
    '',
    'Server Split to Drinal:',
    '',
    'Accounts on Mithaniel Marr and Tunare will be moved to the Drinal server following the patch. The source-servers, along with Drinal, will remain down for a period of time following the completion of the patch in order to allow the split to take place.',
])

FIRST = ('2000-10-03-1', '1480d91bae2d')
BALDIO_URL = 'http://www.tski.co.jp/baldio/patch/20001003.html'
BALDIO_NOTE_BY_0030 = "Has more than the site's text: a Guide Program notice and the server split to Drinal."
BALDIO_NOTE = 'Has the fuller text, which is on the site as another version of this message.'
FIELDS = {
    'slug': '2000-10-03-2',
    'title': 'October 3, 2000',
    'header': 'OCTOBER 3, 2000',
    'patch_date': datetime.datetime(2000, 10, 3, 16, 0, tzinfo=datetime.timezone.utc),
    'patch_number_this_date': 2,
    'patch_year': 2000,
    'patch_type': 'patch',
    'expansion': 'kunark',
    'date_basis': 'unknown',
    'body_plaintext': OCT3,
    'body_markdown': OCT3,
    'source_notes': (
        "Baldio's copy of the October 3, 2000 message. It also has a Guide Program notice and the server split "
        "to Drinal, which Allakhazam's copy leaves out. Its time is the 4:00 pm Allakhazam's copy gives."),
}
TAGS = ['items', 'server']
SOURCES = [
    ('Baldio', BALDIO_URL, '', '', ''),
    ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
]


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _create(apps, fields, tags, sources):
    """Create the message unless its address or title is taken; returns it, or None if it was already there."""
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    existing = PatchMessage.objects.filter(slug=fields['slug']).first()
    if existing is not None:
        if fingerprint(existing.body_plaintext) == fingerprint(fields['body_plaintext']):
            return None  # already added
        raise RuntimeError(f"{fields['slug']} is already used by another message")
    if PatchSlugRedirect.objects.filter(old_slug=fields['slug']).exists():
        raise RuntimeError(f"{fields['slug']} was used before and redirects elsewhere")
    if PatchMessage.objects.filter(title=fields['title']).exists():
        raise RuntimeError(f"the title {fields['title']!r} is taken")
    message = PatchMessage.objects.create(**fields)
    message.tags.set(PatchTag.objects.filter(slug__in=tags))
    PatchSource.objects.bulk_create(
        PatchSource(patch_message=message, position=i, name=name, url=url, translated_from=language,
                    posted=posted, note=note)
        for i, (name, url, language, posted, note) in enumerate(sources))
    return message


def _delete(apps, slug, text):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    message = PatchMessage.objects.filter(slug=slug).first()
    if message is not None and fingerprint(message.body_plaintext) == fingerprint(text):
        message.delete()


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    first = PatchMessage.objects.filter(slug=FIRST[0]).first()
    if first is None or fingerprint(first.body_plaintext) != FIRST[1]:
        return
    _create(apps, {**FIELDS, 'variant_of': first}, TAGS, SOURCES)
    PatchSource.objects.filter(patch_message=first, url=BALDIO_URL, note=BALDIO_NOTE_BY_0030).update(note=BALDIO_NOTE)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    _delete(apps, FIELDS['slug'], OCT3)
    first = PatchMessage.objects.filter(slug=FIRST[0]).first()
    if first is not None:
        PatchSource.objects.filter(patch_message=first, url=BALDIO_URL, note=BALDIO_NOTE).update(note=BALDIO_NOTE_BY_0030)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0031_credit_eqtrade_for_two_1999_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
