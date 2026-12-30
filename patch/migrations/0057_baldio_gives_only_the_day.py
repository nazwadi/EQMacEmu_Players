"""
0053 credited Baldio on four messages, November 21 to December 19, 2000, on the Project 1999 wiki's word that
its text came from those Baldio pages, so their notes said only where the title's time comes from. Baldio's pages
have since been saved and compared: the text matches and each page gives only the day. Say so, as the other
messages 0053 changed do. Undoing this puts the shorter notes back.
"""
from django.db import migrations

SLUGS = ['2000-11-21-1', '2000-11-29-1', '2000-12-07-1', '2000-12-19-1']
BEFORE = "The time in the title is Allakhazam's."
AFTER = "The time in the title is Allakhazam's; Baldio gives only the day."


def forward(apps, schema_editor):
    apps.get_model('patch', 'PatchMessage').objects.filter(slug__in=SLUGS, source_notes=BEFORE).update(source_notes=AFTER)


def backward(apps, schema_editor):
    apps.get_model('patch', 'PatchMessage').objects.filter(slug__in=SLUGS, source_notes=AFTER).update(source_notes=BEFORE)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0056_describe_the_sources'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
