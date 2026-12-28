"""
Add the July 16, 1999 Test Server patch message, which was listed as a known missing message.

EQVault posted it on July 17, 1999 at 2:08 PM PT as "The EverQuest Patch Server was updated with the following
message", and eqtrade.com posted the same text on July 19. The Project 1999 wiki and Dolalin's eq-archives have
it too, citing EQVault. Its entry in the known missing list is removed. Undoing this puts the entry back and
removes the message.
"""
import datetime
import hashlib
import re

from django.db import migrations

CR = '\r\n'
JUL16 = CR.join([
    'The following changes and game play enhancements have been made to the Test Server,',
    '',
    '- The "r" key will now initiate the "/tell" command.',
    '- The /surname command has been added, which allows a player of 20th level or greater to issue his or her ',
    'character a last name.',
    '- If a character is knocked unconscious, and has no stamina, the player will still regain consciousness.',
    '- Players are no longer able to cast Shadowstep next to a zone point and teleport to an area past the teleport ',
    'region, which is inaccessible to other characters.',
    '- If a player is too far from a corpse while attempting to perform the /loot command, a message will now be given.',
    '- If the user was under the effect of either Treeform or Minor Illusion, then had Spirit of Wolf cast on them, the ',
    'player would be able to move in their altered state - This is no longer possible.',
    '- If a character is blinded, the chat box will no longer flash.',
    '- The Eye of Zomm now allows the caster to travel up and down.',
    '- If a shuriken or throwing knife is equipped, then unequipped, the weapon will no longer remain on the character ',
    'model.',
    "- When player dispels minor illusion, the character's weapons will no longer disappear from the character model.",
    '- Monk trainers will now train Instill Doubt.',
    '- The EverQuest Team',
])

FIELDS = {
    'slug': '1999-07-16-1',
    'title': 'July 16, 1999  5:00pm',
    'header': 'July 16th, 5:00pm',
    'patch_date': datetime.datetime(1999, 7, 16, 17, 0, tzinfo=datetime.timezone.utc),
    'patch_number_this_date': 1,
    'patch_year': 1999,
    'patch_type': 'patch',
    'expansion': 'classic',
    'date_basis': 'posted',
    'body_plaintext': JUL16,
    'body_markdown': JUL16,
    'source_notes': (
        'EQVault posted it as "The EverQuest Patch Server was updated with the following message". Most of its '
        'text is repeated in the July 27, 1999 message.'),
}
TAGS = ['class_changes', 'items', 'zones', 'server']
EQVAULT = 'http://web.archive.org/web/20020206130950/eqvault.ign.com/archive/19990711.shtml'
SOURCES = [
    ('eqvault.ign.com', EQVAULT, '', 'July 17, 1999 at 2:08 PM PT', ''),
    ('eqtrade.com', 'http://web.archive.org/web/20001206022800/http://www.eqtrade.com/cgi/news.pl?id=5', '',
     'July 19, 1999 at 13:37 CST', ''),
    ('jcss.net', 'http://web.archive.org/web/http://www3.jcss.net/~rpg/eqi/news/99-7-16.htm', 'Japanese', '',
     'Cited by the Project 1999 wiki.'),
    ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt',
     '', '', ''),
]
MISSING = {
    'date': datetime.date(1999, 7, 16),
    'description': 'Test server patch (July 16th, 5:00pm)',
    'source_name': 'eqvault.ign.com',
    'source_url': EQVAULT,
    'translated_from': '',
    'note': 'Most of its text is repeated in the July 27, 1999 message. A Japanese copy is on jcss.net.',
}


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
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    _create(apps, FIELDS, TAGS, SOURCES)
    KnownMissingMessage.objects.filter(date=MISSING['date'], description=MISSING['description']).delete()


def remove(apps, schema_editor):
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    _delete(apps, FIELDS['slug'], JUL16)
    KnownMissingMessage.objects.get_or_create(date=MISSING['date'], description=MISSING['description'],
                                              defaults=MISSING)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0032_fuller_october_3_2000_version'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
