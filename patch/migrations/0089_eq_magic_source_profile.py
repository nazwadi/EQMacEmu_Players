"""
Give the EQ_Magic mailing list a source profile.

Migration 0085 credits "EQ_Magic mailing list" on 1999-05-27-1 but added no profile for it, so it had no page at
/patch/source/<key>/ and the patch.W001 check warned about it. The description says only what the site's copy shows:
the list's archive is read in Dolalin's eq-archives, at the address given.
"""
from django.db import migrations

NAME = 'EQ_Magic mailing list'
KEY = 'eq-magic-mailing-list'
DESCRIPTION = "The EQ_Magic mailing list, read in the copy of its archive kept in Dolalin's eq-archives."
HOME_URL = 'https://github.com/dbsanfte/eq-archives/tree/master/mailing-lists/EQ_Magic'


def add(apps, schema_editor):
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    SourceProfile.objects.get_or_create(name=NAME, defaults={'key': KEY, 'description': DESCRIPTION,
                                                             'home_url': HOME_URL})


def remove(apps, schema_editor):
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    SourceProfile.objects.filter(name=NAME, description=DESCRIPTION).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0088_narrow_server_infrastructure'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
