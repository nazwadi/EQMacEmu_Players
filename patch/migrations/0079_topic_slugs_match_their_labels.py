"""
Give four topics slugs that match their labels, for their addresses at /patch/topic/<slug>/: bugfix -> bug-fixes,
content -> new-content, class_changes -> class-changes, server -> server-infrastructure. The old addresses
(/patch/tag/<old>/) redirect for good (patch.listing.tag_moved), and ?tag=<old> is read as the new slug
(patch.tagging.RENAMED_TOPICS). A topic is renamed only if it has the old slug and its expected name, and no topic
has the new slug already. Undoing this puts the old slugs back.
"""
from django.db import migrations

# (old slug, new slug, the topic's name)
RENAMES = [
    ('bugfix', 'bug-fixes', 'Bug Fixes'),
    ('content', 'new-content', 'New Content'),
    ('class_changes', 'class-changes', 'Class Changes'),
    ('server', 'server-infrastructure', 'Server Infrastructure'),
]


def _rename(apps, forward):
    PatchTag = apps.get_model('patch', 'PatchTag')
    for old, new, name in RENAMES:
        source, target = (old, new) if forward else (new, old)
        if PatchTag.objects.filter(slug=target).exists():
            continue
        PatchTag.objects.filter(slug=source, name=name).update(slug=target)


def forward(apps, schema_editor):
    _rename(apps, True)


def backward(apps, schema_editor):
    _rename(apps, False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0078_ban_notice_is_news'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
