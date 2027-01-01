"""
Point best-in-slot entry 1731 (Monk, Hands) at TAKP's Basoon Haste Gauntlets.

The entry named item 32612, an altered copy of Basoon Haste Gauntlets that existed only in this site's earlier game
database (a fork of Project Quarm's). Since the game database was loaded from TAKP's release of 2026-11-18, 32612 no
longer exists; TAKP's item of the same name is 11535. The entry's name already matches, so only the ID changes.

This code is also a template for other servers, whose databases don't have this entry: the change is made only
when entry 1731 is exactly the one described, and is otherwise skipped.
"""
from django.db import migrations

ENTRY = dict(id=1731, class_id=7, slot='Hands', item_name='Basoon Haste Gauntlets')
OLD_ITEM, NEW_ITEM = 32612, 11535


def forwards(apps, schema_editor):
    apps.get_model('items', 'BISEntry').objects.filter(**ENTRY, item_id=OLD_ITEM).update(item_id=NEW_ITEM)


def backwards(apps, schema_editor):
    apps.get_model('items', 'BISEntry').objects.filter(**ENTRY, item_id=NEW_ITEM).update(item_id=OLD_ITEM)


class Migration(migrations.Migration):
    dependencies = [
        ('items', '0007_patch_history_only'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
