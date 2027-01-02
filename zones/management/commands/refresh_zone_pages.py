"""
Make the zone pages read the game database again (zones.reference caches their game data).

The pages notice most changes by themselves: a new TAKP release (load_takp_release also clears the cache) or an edited
game table gives them new cache keys within a minute, and cached data expires after a day. Run this after a change
they might miss, or to build the pages ahead so the first visitors don't wait:

    python manage.py refresh_zone_pages                  # every zone page is built again on its next visit
    python manage.py refresh_zone_pages --build          # ... and build them all now
    python manage.py refresh_zone_pages --build sebilis chardok
"""
import time

from django.core.management.base import BaseCommand

from common.models.zones import Zone
from zones import reference


class Command(BaseCommand):
    help = "Make the zone pages read the game database again; --build builds them now."

    def add_arguments(self, parser):
        parser.add_argument('zones', nargs='*', help='Short names of the zones to build (default: every zone)')
        parser.add_argument('--build', action='store_true', help='Build the zones\' data now, not on the next visit')

    def handle(self, *args, **options):
        generation = reference.new_generation()
        self.stdout.write(f'Zone pages now at generation {generation}: they read the game database again.')
        if not options['build']:
            return
        names = options['zones'] or list(Zone.objects.order_by('short_name').values_list('short_name', flat=True))
        started = time.monotonic()
        built = 0
        for short_name in names:
            if reference.get_zone_reference(short_name) is None:
                self.stderr.write(f'  {short_name}: no such zone')
                continue
            built += 1
        self.stdout.write(self.style.SUCCESS(f'Built {built} zone{"s" if built != 1 else ""} in '
                                             f'{time.monotonic() - started:.1f} s.'))
