"""
Place the zone guide's sections under the Project 1999 Wiki's zone page headings: Map, Camps, Dangers, Benefits,
Traveling To and From. Only ZoneSection.placement (the page heading a section sits under) changes; no heading, body,
anchor or other text is touched, so `manage.py zone_guide_check` still passes.

    maps                               -> map
    information (Travel to and from)   -> travel
    hunting, copied from dangers       -> dangers
    hunting, copied from benefits      -> benefits
    hunting, any other                 -> camps

Undoing it puts them back: map -> maps, travel -> information, camps, dangers and benefits -> hunting.
"""
from django.db import migrations, models

FORWARD = {'maps': 'map', 'information': 'travel'}
BACKWARD = {'map': 'maps', 'travel': 'information', 'camps': 'hunting', 'dangers': 'hunting', 'benefits': 'hunting'}
HUNTING_FIELDS = {'dangers': 'dangers', 'benefits': 'benefits'}  # ZonePage field -> placement


def hunting_placement(migrated_from):
    """A 'hunting' section's new placement, from the ZonePage field it was copied from (zonepage:<id>:<field>)."""
    field = migrated_from.rsplit(':', 1)[-1] if migrated_from else ''
    return HUNTING_FIELDS.get(field, 'camps')


def forward(apps, schema_editor):
    ZoneSection = apps.get_model('zones', 'ZoneSection')
    for old, new in FORWARD.items():
        ZoneSection.objects.filter(placement=old).update(placement=new)
    for section in ZoneSection.objects.filter(placement='hunting').only('id', 'migrated_from'):
        ZoneSection.objects.filter(pk=section.pk).update(placement=hunting_placement(section.migrated_from))


def backward(apps, schema_editor):
    ZoneSection = apps.get_model('zones', 'ZoneSection')
    for new, old in BACKWARD.items():
        ZoneSection.objects.filter(placement=new).update(placement=old)


PLACEMENTS_BEFORE = [('overview', 'Overview'), ('information', 'Zone information'), ('maps', 'Maps and locations'),
                     ('hunting', 'Hunting and camps'), ('lore', 'History and lore'),
                     ('changes', 'How this zone changed')]
PLACEMENTS_AFTER = [('overview', 'Overview'), ('map', 'Map'), ('camps', 'Camps'), ('dangers', 'Dangers'),
                    ('benefits', 'Benefits'), ('travel', 'Traveling To and From'), ('lore', 'History and lore'),
                    ('changes', 'How this zone changed')]
BOTH = PLACEMENTS_BEFORE + [p for p in PLACEMENTS_AFTER if p not in PLACEMENTS_BEFORE]
HELP = 'The standard heading of the zone page this section sits under.'


class Migration(migrations.Migration):

    dependencies = [
        ('zones', '0006_copy_zone_pages'),
    ]

    operations = [
        # Both sets of choices while the rows move (choices are not checked in the database; this keeps the
        # historical model's validation honest in either direction)
        migrations.AlterField('zonesection', 'placement',
                              models.CharField(max_length=16, choices=BOTH, help_text=HELP)),
        migrations.RunPython(forward, backward),
        migrations.AlterField('zonesection', 'placement',
                              models.CharField(max_length=16, choices=PLACEMENTS_AFTER, help_text=HELP)),
    ]
