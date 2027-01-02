"""
Copy every ZonePage (zones_zonepage) into the zone guide: one ZoneGuide per zone, a ZoneSection or ZoneFact per
field that has text. The text is copied byte for byte: no splitting, trimming or other edits. NULL and empty fields
make no row. ZonePage and its table are left as they are.

`manage.py zone_guide_check` recomputes the sha256 of every original field and compares it with its copy. Undoing
this migration deletes the copies (the rows whose migrated_from names a ZonePage) and the guides left empty.
"""
from django.db import migrations

# ZonePage field -> where its text goes: ('fact', label, order) or ('section', placement, heading, order, columns)
FIELDS = [
    ('level_of_monsters', ('fact', 'Level of monsters', 10)),
    ('types_of_monsters', ('fact', 'Types of monsters', 20)),
    ('description', ('section', 'overview', '', 10, False)),
    ('travel_to_from', ('section', 'information', 'Travel to and from', 10, False)),
    ('map', ('section', 'maps', 'Annotated map', 10, True)),
    ('dangers', ('section', 'hunting', 'Dangers', 10, False)),
    ('benefits', ('section', 'hunting', 'Benefits', 20, False)),
    ('history_lore', ('section', 'lore', '', 10, False)),
]
ANCHORS = {'description': 'guide-overview', 'travel_to_from': 'guide-travel-to-and-from',
           'map': 'guide-annotated-map', 'dangers': 'guide-dangers', 'benefits': 'guide-benefits',
           'history_lore': 'guide-lore'}
PREFIX = 'zonepage:'


def migrated_from(page_id, field):
    return f'{PREFIX}{page_id}:{field}'


def guide_rows(page):
    """
    The facts and sections a ZonePage becomes, as (kind, fields) pairs; page is a mapping of ZonePage's columns.
    Values are the stored text unchanged.
    """
    rows = []
    for field, target in FIELDS:
        text = page.get(field)
        if text is None or text == '':
            continue
        if target[0] == 'fact':
            _, label, order = target
            rows.append(('fact', {'label': label, 'value': text, 'order': order,
                                  'migrated_from': migrated_from(page['id'], field)}))
        else:
            _, placement, heading, order, columns = target
            rows.append(('section', {'placement': placement, 'heading': heading, 'anchor': ANCHORS[field],
                                     'order': order, 'body': text, 'columns': columns,
                                     'migrated_from': migrated_from(page['id'], field)}))
    return rows


def copy_pages(apps, schema_editor):
    ZonePage = apps.get_model('zones', 'ZonePage')
    ZoneGuide = apps.get_model('zones', 'ZoneGuide')
    ZoneSection = apps.get_model('zones', 'ZoneSection')
    ZoneFact = apps.get_model('zones', 'ZoneFact')
    columns = ['id', 'short_name'] + [field for field, _ in FIELDS]
    for page in ZonePage.objects.order_by('id').values(*columns):
        if not page['short_name']:
            continue  # no zone to attach it to; zone_guide_check reports it
        guide, _ = ZoneGuide.objects.get_or_create(short_name=page['short_name'])
        taken = set(ZoneSection.objects.filter(guide=guide).values_list('anchor', flat=True))
        for kind, values in guide_rows(page):
            if kind == 'fact':
                ZoneFact.objects.create(guide=guide, **values)
                continue
            anchor, n = values['anchor'], 2
            while values['anchor'] in taken:  # a second ZonePage for the same zone
                values['anchor'], n = f'{anchor}-{n}', n + 1
            taken.add(values['anchor'])
            ZoneSection.objects.create(guide=guide, **values)


def delete_copies(apps, schema_editor):
    ZoneGuide = apps.get_model('zones', 'ZoneGuide')
    ZoneSection = apps.get_model('zones', 'ZoneSection')
    ZoneFact = apps.get_model('zones', 'ZoneFact')
    ZoneSection.objects.filter(migrated_from__startswith=PREFIX).delete()
    ZoneFact.objects.filter(migrated_from__startswith=PREFIX).delete()
    ZoneGuide.objects.filter(sections__isnull=True, facts__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('zones', '0005_zone_guide_and_zem'),
    ]

    operations = [
        migrations.RunPython(copy_pages, delete_copies),
    ]
