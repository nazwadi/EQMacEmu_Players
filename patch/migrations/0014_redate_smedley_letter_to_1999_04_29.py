from datetime import datetime, timezone

from django.db import migrations

# John Smedley's "Hello All" letter was filed as "1999 04 27", but Allakhazam and the Project 1999 wiki
# date its text April 29, 1999, and it reports the router upgrade that the April 28 message says was
# done "this morning", so it can't be from the 27th. It says it was written after 7:30pm. Its old
# address redirects to the new one.
OLD_TITLE, OLD_SLUG = '1999 04 27', '1999-04-27-1'
NEW_TITLE, NEW_SLUG = '1999 04 29 2', '1999-04-29-2'
WRITTEN = datetime(1999, 4, 29, 19, 30, tzinfo=timezone.utc)
NOTE = (
    ' Redated from April 27 to April 29, 1999: Allakhazam and the Project 1999 wiki date it April 29, '
    'and it reports the router upgrade that the April 28 message says was done that morning.'
)


def redate(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    alias = schema_editor.connection.alias
    message = PatchMessage.objects.using(alias).filter(title=OLD_TITLE, slug=OLD_SLUG).first()
    if message is None:
        return
    message.title, message.slug = NEW_TITLE, NEW_SLUG
    message.patch_date, message.patch_year, message.patch_number_this_date = WRITTEN, WRITTEN.year, 2
    message.source_notes = (message.source_notes or '') + NOTE
    message.save(update_fields=['title', 'slug', 'patch_date', 'patch_year', 'patch_number_this_date', 'source_notes'])
    PatchSlugRedirect.objects.using(alias).get_or_create(old_slug=OLD_SLUG, defaults={'patch_message': message})


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0013_patchslugredirect'),
    ]

    operations = [
        migrations.RunPython(redate, migrations.RunPython.noop),
    ]
