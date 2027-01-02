"""
Check that the zone guide holds every ZonePage field's text unchanged (migration 0006_copy_zone_pages).

For every ZonePage row and field, the sha256 of the stored text is compared with the sha256 of the ZoneSection or
ZoneFact copied from it (migrated_from "zonepage:<id>:<field>"). An empty or NULL field must have no copy; a field
with text exactly one, with the same checksum. Copies that no longer match a ZonePage field are listed too. Reads
only; exits with an error when anything differs.

    python manage.py zone_guide_check
"""
import hashlib

from django.core.management.base import BaseCommand, CommandError

from zones.models import ZoneFact, ZonePage, ZoneSection

FIELDS = ('level_of_monsters', 'types_of_monsters', 'description', 'travel_to_from', 'map', 'dangers', 'benefits',
          'history_lore')


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def compare(pages, copies):
    """
    pages: ZonePage rows as mappings; copies: {migrated_from: [(guide short_name, text)]}. Returns (checked, problems).
    """
    checked, problems, seen = 0, [], set()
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
            checked += 1
            if not page['short_name']:
                problems.append(f'{key}: the ZonePage has no short name, so its text was not copied')
            elif len(found) != 1:
                problems.append(f'{key} ({page["short_name"]}): {len(found)} copies, expected 1')
            elif found[0][0] != page['short_name']:
                problems.append(f'{key}: copied to the guide of {found[0][0]}, not {page["short_name"]}')
            elif digest(found[0][1]) != digest(text):
                problems.append(f'{key} ({page["short_name"]}): sha256 {digest(found[0][1])[:12]}… differs from '
                                f'the original {digest(text)[:12]}…')
    for key in sorted(set(copies) - seen):
        problems.append(f'{key}: a copy whose ZonePage field no longer exists')
    return checked, problems


class Command(BaseCommand):
    help = "Check that the zone guide holds every ZonePage field's text byte for byte (sha256)."

    def handle(self, *args, **options):
        pages = list(ZonePage.objects.order_by('id').values('id', 'short_name', *FIELDS))
        copies = {}
        for model, text_field in ((ZoneSection, 'body'), (ZoneFact, 'value')):
            for key, short_name, text in (model.objects.filter(migrated_from__startswith='zonepage:')
                                          .values_list('migrated_from', 'guide__short_name', text_field)):
                copies.setdefault(key, []).append((short_name, text))
        checked, problems = compare(pages, copies)
        for problem in problems:
            self.stdout.write(self.style.ERROR(problem))
        if problems:
            raise CommandError(f'{len(problems)} problems in {checked} fields of {len(pages)} zone pages.')
        self.stdout.write(self.style.SUCCESS(
            f'All {checked} fields with text in {len(pages)} zone pages match their copies (sha256); '
            f'{len(pages) * len(FIELDS) - checked} empty fields have none, as expected.'))
