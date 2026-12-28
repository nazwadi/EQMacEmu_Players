"""
Link the Beta 3 CD messages to the LanternEQ team's write-up of that CD, say where else the beta messages are, and
record where the launch day message (March 16, 1999) came from.

The LanternEQ team's "EverQuest Beta 3 Client Analysis" includes the text of the CD's eqnews.txt and revision.txt;
all 28 messages from July to October 1998 are in it. Dolalin's eq-archives and the Project 1999 wiki's Beta Patch
Notes page have them too. The Phase 4 beta CD messages stay linked to eq-archives, which records that their English
text was found on that CD.

The Project 1999 wiki's Patch Notes page has the March 16, 1999 message, taken from a jcss.net page. That page is
in Japanese: under "1999/3/16" it gives the message and credits EQVault, March 16. So the English is a translation.

Only rows still holding what 0024 set are changed, and a note is added only where there is none.
"""
import hashlib
import re

from django.db import migrations

DOLALIN_BETA = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt'
LANTERNEQ_BETA_3 = 'https://docs.google.com/document/d/1E2D3dOx-5-tguffQ8_Q1UkL7eZbZZQmYRdqr7uD1b4A/edit'

BETA_3 = ('EverQuest Beta 3 CD, revision.txt', 'EverQuest Beta 3 CD, eqnews.txt')
PHASE_4 = 'EverQuest Phase 4 beta CD, eqnews.txt'

BETA_3_NOTE = (
    "The link is the LanternEQ team's write-up of the Beta 3 CD, which includes this file. Dolalin's eq-archives "
    "(beta-patch-notes.txt) and the Project 1999 wiki's Beta Patch Notes page have the message too.")
PHASE_4_NOTE = (
    "The link is Dolalin's eq-archives (beta-patch-notes.txt), which records that this English text was found in "
    "the Phase 4 beta CD's eqnews.txt. The Project 1999 wiki's Beta Patch Notes page has the message too.")

# (address, text fingerprint)
LAUNCH_DAY = ('1999-03-16-1', 'ae86ed2b3e4d')
JCSS_99_3_15 = 'http://web.archive.org/web/20010312012332/http://www3.jcss.net/~rpg/eqi/news/99-3-15.htm'
OLD_IMPORT = 'Combined EverQuest live server patch archive, 1999–2010'
LAUNCH_DAY_NOTE = (
    "The Project 1999 wiki's Patch Notes page gives this text, taken from this jcss.net page. The page has the "
    "message in Japanese under 1999/3/16 and credits EQVault, March 16.")


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def link(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for message in PatchMessage.objects.filter(source_name__in=BETA_3, source_url=DOLALIN_BETA):
        message.source_url = LANTERNEQ_BETA_3
        message.source_notes = message.source_notes or BETA_3_NOTE
        message.save(update_fields=['source_url', 'source_notes'])
    PatchMessage.objects.filter(source_name=PHASE_4, source_url=DOLALIN_BETA, source_notes__in=['', None]).update(
        source_notes=PHASE_4_NOTE)

    slug, fp = LAUNCH_DAY
    message = PatchMessage.objects.filter(slug=slug).first()
    if message is not None and fingerprint(message.body_plaintext) == fp and not message.source_name:
        message.source_name, message.source_url, message.translated_from = 'jcss.net', JCSS_99_3_15, 'Japanese'
        if message.source_notes in ('', None, OLD_IMPORT):
            message.source_notes = LAUNCH_DAY_NOTE
        message.save(update_fields=['source_name', 'source_url', 'translated_from', 'source_notes'])


def unlink(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.filter(slug=LAUNCH_DAY[0], source_name='jcss.net', source_url=JCSS_99_3_15).update(
        source_name='', source_url='', translated_from='')
    PatchMessage.objects.filter(source_notes=LAUNCH_DAY_NOTE).update(source_notes=OLD_IMPORT)
    PatchMessage.objects.filter(source_notes__in=[BETA_3_NOTE, PHASE_4_NOTE]).update(source_notes='')
    PatchMessage.objects.filter(source_name__in=BETA_3, source_url=LANTERNEQ_BETA_3).update(source_url=DOLALIN_BETA)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0025_clear_old_import_note_where_sourced'),
    ]

    operations = [
        migrations.RunPython(link, unlink),
    ]
