"""
Give the four messages 0063 added the tags patch/tagging.py gives their text, as every other added message has,
in place of the tags chosen by hand there. 2001-10-31-2 matches none of the tag words and is left untagged.

Only messages whose tags are still 0063's are changed. Undoing this puts 0063's tags back.
"""
from django.db import migrations

# slug: (0063's tags, the tagger's)
TAGS = {
    '2000-08-23-2': (['bugfix', 'content', 'items', 'spells', 'ui'], ['bugfix', 'spells', 'items', 'zones']),
    '2001-02-21-2': (['bugfix', 'items', 'spells'], ['bugfix', 'class_changes', 'spells', 'items', 'server']),
    '2001-04-17-2': (['bugfix', 'content', 'items', 'tradeskills', 'ui'], ['bugfix', 'class_changes', 'items']),
    '2001-10-31-2': (['content', 'zones'], []),
}


def _switch(apps, forward):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchTag = apps.get_model('patch', 'PatchTag')
    for slug, (by_hand, by_tagger) in TAGS.items():
        old, new = (by_hand, by_tagger) if forward else (by_tagger, by_hand)
        message = PatchMessage.objects.filter(slug=slug).first()
        if message is None or sorted(message.tags.values_list('slug', flat=True)) != sorted(old):
            continue
        message.tags.set(PatchTag.objects.filter(slug__in=new))


def forward(apps, schema_editor):
    _switch(apps, True)


def backward(apps, schema_editor):
    _switch(apps, False)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0067_add_baldio_hotfix_of_november_7_2008'),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
