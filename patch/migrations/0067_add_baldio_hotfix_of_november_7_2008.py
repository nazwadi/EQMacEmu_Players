"""
Add Baldio's hotfix of November 7, 2008, which only Baldio is known to have.

Two of its five lines (the rare NPCs in Toskirakk and the Bloody Kithicor raid) are also in the site's October 29,
2008 message, which joins several days' notes; the other three are on no site message. It is added as 0065 added
Baldio's other pages: credited to Baldio, dated by its page at the start of the day, typed as a hotfix, with the
expansion of the message before it and the tags patch/tagging.py gives the text. The notes name the shared lines.

Undoing this removes it.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
SLUG = '2008-11-07-1'
URL = 'http://www.tski.co.jp/baldio/patch/20081107.html'
TEXT = CR.join([
    "Hotfix:",
    "",
    "- Fixed some rare NPCs in Toskirakk that were spawning far too often.",
    "- Fixed some rare NPCs in the Korascian Warrens that were not spawning often enough.",
    "- Requesting the Bloody Kithicor raid will now result in the proper instance.",
    "- Navrn K`Val, Thaliv T`Kysh and Vyntal Zintha now carry the false orders.",
    "- Made the rares in Old Bloodfields less rare.",
])
NOTES = ('Baldio, a Japanese site, has the only copy found, on its page 20081107. Two of its lines, on the rare NPCs '
         'in Toskirakk and the Bloody Kithicor raid, are also in the October 29, 2008 message.')
TAGS = ['bugfix', 'zones']


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    existing = PatchMessage.objects.filter(slug=SLUG).first()
    if existing is not None:
        if fingerprint(existing.body_plaintext) == fingerprint(TEXT):
            return
        raise RuntimeError(f"{SLUG} is already used by another message")
    if PatchSlugRedirect.objects.filter(old_slug=SLUG).exists():
        raise RuntimeError(f"{SLUG} was used before and redirects elsewhere")
    start = datetime.datetime(2008, 11, 7, tzinfo=datetime.timezone.utc)
    if PatchMessage.objects.filter(patch_date__gte=start, patch_date__lt=start + datetime.timedelta(days=1)).exists() \
            or PatchMessage.objects.filter(title='November 7, 2008').exists():
        raise RuntimeError("another message is already dated November 7, 2008")
    message = PatchMessage.objects.create(
        slug=SLUG, title='November 7, 2008', header='NOVEMBER 7, 2008', patch_date=start, patch_number_this_date=1,
        patch_year=2008, patch_type='hotfix', expansion='sod', date_basis='unknown', body_plaintext=TEXT,
        body_markdown=TEXT, source_notes=NOTES)
    message.tags.set(PatchTag.objects.filter(slug__in=TAGS))
    PatchSource.objects.create(patch_message=message, position=0, name='Baldio', url=URL)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    message = PatchMessage.objects.filter(slug=SLUG).first()
    if message is not None and fingerprint(message.body_plaintext) == fingerprint(TEXT):
        message.delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0066_last_edited_times_on_44_forum_messages'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
