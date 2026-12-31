"""
Remove 2001-03-06-2, the fuller March 6, 2001 message 0071 added from Neriak.COM's copy, and keep what it added as a
note on 2001-03-06-1: Neriak.COM's copy is listed there already, and its patch notes are word for word the site's,
so a second message only repeats them. The note quotes the Fan Faire announcement that opens Neriak.COM's copy.
The old address redirects to 2001-03-06-1.

Undoing this puts 2001-03-06-2 back as 0071 added it and removes the note and redirect.
"""
import importlib

from django.db import migrations

SLUG, KEEP = '2001-03-06-2', '2001-03-06-1'
FAN_FAIRE = '\r\n'.join([
    '*The Fan Faire comes home!*',
    '',
    'The next EverQuest Fan Faire will be held April 6 - April 7, 2001 at the Sheraton San Diego Hotel and Marina. We '
    'expect this one to sell out quicker than Baltimore not only because the weather will be warmer, but also because '
    "it's a safe bet to say you'll get to meet even more Verant personalities since our offices are local. Don't delay "
    'with registration because you may get left out!',
    '',
    'The registration deadline is March 28th.  Go to http://www.station.sony.com/fanfaire for details.',
])
NOTE = ('The copy on Neriak.COM, an EverQuest fan site, opens with an announcement before the patch notes:\r\n\r\n'
        + FAN_FAIRE)


def _added():
    return importlib.import_module('patch.migrations.0071_add_three_neriak_messages')


def fold(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    added = _added()
    fields = added.MESSAGES[SLUG][0]
    extra = PatchMessage.objects.filter(slug=SLUG).first()
    keep = PatchMessage.objects.filter(slug=KEEP, source_notes='').first()
    if extra is None or keep is None or added.fingerprint(extra.body_plaintext) != added.fingerprint(
            fields['body_plaintext']):
        return
    if PatchSlugRedirect.objects.filter(old_slug=SLUG).exists():
        raise RuntimeError(f'{SLUG} already redirects somewhere')
    extra.delete()
    keep.source_notes = NOTE
    keep.save(update_fields=['source_notes'])
    PatchSlugRedirect.objects.create(old_slug=SLUG, patch_message=keep)


def unfold(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    PatchSource = apps.get_model('patch', 'PatchSource')
    PatchTag = apps.get_model('patch', 'PatchTag')
    added = _added()
    fields, tags, posted, variant_of = added.MESSAGES[SLUG]
    keep = PatchMessage.objects.filter(slug=KEEP, source_notes=NOTE).first()
    if keep is None or PatchMessage.objects.filter(slug=SLUG).exists():
        return
    PatchSlugRedirect.objects.filter(old_slug=SLUG, patch_message=keep).delete()
    keep.source_notes = ''
    keep.save(update_fields=['source_notes'])
    message = PatchMessage.objects.create(slug=SLUG, variant_of=keep, **fields)
    message.tags.set(PatchTag.objects.filter(slug__in=tags))
    PatchSource.objects.create(patch_message=message, position=0, name=added.NAME, url=added.URL, posted=posted)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0072_usenet_posting_days_and_notes'),
    ]

    operations = [
        migrations.RunPython(fold, unfold),
    ]
