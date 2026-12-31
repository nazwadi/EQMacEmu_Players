"""
Give the five developer posts titles that say what they are, in the site's "Kind: Date" style. Only the title, the
site's own label, changes: each message's header (its original heading) and text stay exactly as they are. The
pages and their addresses are unchanged.

Only a message still holding its old title is changed. Undoing this puts the old titles back.
"""
from django.db import migrations
from django.utils import timezone

# slug: (old title, new title)
TITLES = {
    '1999-05-21-1': ('May 21, 1999', 'Enchanter Changes in the Next Update: May 21, 1999'),
    '2000-03-14-1': ('March 14, 2000', "New Producer's Letter on Customer Service Policy: March 14, 2000"),
    '2000-08-31-1': ('August 31, 2000', 'Answers on Enchanter Illusions: August 31, 2000'),
    '2001-01-14-1': ("January 14, 2001  Producer's Letter", "Producer's Letter on the Experience System: January 14, 2001"),
    '2001-09-18-1': ('September 18, 2001  6:00 pm', 'Melee Changes on the Test Server: September 18, 2001'),
}


def _retitle(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for slug, (old, new) in TITLES.items():
        before, after = (old, new) if forward else (new, old)
        if PatchMessage.objects.filter(title=after).exclude(slug=slug).exists():
            raise RuntimeError(f'the title {after!r} is taken')
        # update() writes only these columns: the header and text are never touched
        PatchMessage.objects.filter(slug=slug, title=before).update(title=after, updated_at=timezone.now())


def retitle(apps, schema_editor):
    _retitle(apps, True)


def restore(apps, schema_editor):
    _retitle(apps, False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0076_change_notices_hotfix_and_developer_posts'),
    ]

    operations = [
        migrations.RunPython(retitle, restore),
    ]
