"""
Remove the old zone guide table (zones_zonepage), whose 150 rows migration 0006_copy_zone_pages copied byte for byte
into ZoneGuide, ZoneSection and ZoneFact; the pages read those copies.

The table is removed only if every one of its fields still matches its copy (sha256), the check the retired
`zone_guide_check` command made; otherwise the migration stops and lists what differs, and nothing is removed.
Back the table up before running this (the deploy steps give the command). Undoing this migration recreates the
table empty: its rows come back only from that backup.
"""
import hashlib

from django.db import migrations

FIELDS = ('level_of_monsters', 'types_of_monsters', 'description', 'travel_to_from', 'map', 'dangers', 'benefits',
          'history_lore')


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def compare(pages, copies):
    """pages: ZonePage rows as mappings; copies: {migrated_from: [(guide short_name, text)]}. Returns problems."""
    problems, seen = [], set()
    for page in pages:
        for field in FIELDS:
            key = f"zonepage:{page['id']}:{field}"
            seen.add(key)
            text = page[field]
            found = copies.get(key, [])
            if text is None or text == '':
                if found:
                    problems.append(f'{key} ({page["short_name"]}): the field is empty but has {len(found)} copies')
                continue
            if not page['short_name']:
                problems.append(f'{key}: the row has no short name, so its text was not copied')
            elif len(found) != 1:
                problems.append(f'{key} ({page["short_name"]}): {len(found)} copies, expected 1')
            elif found[0][0] != page['short_name']:
                problems.append(f'{key}: copied to the guide of {found[0][0]}, not {page["short_name"]}')
            elif digest(found[0][1]) != digest(text):
                problems.append(f'{key} ({page["short_name"]}): sha256 {digest(found[0][1])[:12]}… differs from '
                                f'the original {digest(text)[:12]}…')
    for key in sorted(set(copies) - seen):
        problems.append(f'{key}: a copy whose original field no longer exists')
    return problems


def check_copies(apps, schema_editor):
    ZonePage = apps.get_model('zones', 'ZonePage')
    pages = list(ZonePage.objects.order_by('id').values('id', 'short_name', *FIELDS))
    copies = {}
    for model, text_field in (('ZoneSection', 'body'), ('ZoneFact', 'value')):
        rows = (apps.get_model('zones', model).objects.filter(migrated_from__startswith='zonepage:')
                .values_list('migrated_from', 'guide__short_name', text_field))
        for key, short_name, text in rows:
            copies.setdefault(key, []).append((short_name, text))
    problems = compare(pages, copies)
    if problems:
        raise RuntimeError('zones_zonepage was not removed: its text no longer matches the zone guide copies.\n'
                           + '\n'.join(problems))


class Migration(migrations.Migration):

    dependencies = [
        ('zones', '0010_fact_value_optional'),
    ]

    operations = [
        migrations.RunPython(check_copies, migrations.RunPython.noop),
        migrations.DeleteModel(name='ZonePage'),
    ]
