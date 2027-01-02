"""
Record a TAKP database release that is already loaded in the game database (zones.GameDataRelease), for a load done
before `manage.py load_takp_release` recorded its loads, or done another way. The zone pages' downloads name the
latest release recorded. Nothing is read from or written to the game database.

Usage:
    python manage.py record_takp_release --date 2026-11-18 --commit 15e39a3 \\
        --sha256 86a0ad58...6a69 --url https://github.com/EQMacEmu/Server/raw/main/utils/sql/database_full/alkabor_latest.zip \\
        --loaded-at 2027-01-01

Run it only for a release the game database really holds: nothing here can check that. A release with the same
SHA-256 (or, without one, the same date and commit) already recorded is not recorded again.
"""
import datetime
import re

from django.core.management.base import BaseCommand, CommandError

from zones.models import GameDataRelease


def parse_date(value):
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise CommandError(f'{value!r} is not a date (YYYY-MM-DD).')


class Command(BaseCommand):
    help = 'Record a TAKP release already loaded into the game database, for the zone pages\' downloads to name.'

    def add_arguments(self, parser):
        parser.add_argument('--date', required=True, help="The release's date (YYYY-MM-DD), as in alkabor_<date>.sql")
        parser.add_argument('--commit', default='', help='The EQMacEmu/Server commit the release comes from')
        parser.add_argument('--sha256', default='', help='The SHA-256 of the release file (alkabor_latest.zip)')
        parser.add_argument('--url', default='', help='Where the release file was downloaded from')
        parser.add_argument('--loaded-at', default='', help='When it was loaded (YYYY-MM-DD); today if not given')
        parser.add_argument('--notes', default='')

    def handle(self, *args, **options):
        release_date = parse_date(options['date'])
        sha256 = options['sha256'].strip().lower()
        if sha256 and not re.fullmatch(r'[0-9a-f]{64}', sha256):
            raise CommandError('--sha256 takes the 64 hexadecimal digits sha256sum prints.')
        commit = options['commit'].strip()
        if commit and not re.fullmatch(r'[0-9a-f]{7,40}', commit):
            raise CommandError('--commit takes a git commit hash (7 to 40 hexadecimal digits).')
        if options['loaded_at']:
            day = parse_date(options['loaded_at'])
            loaded_at = datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc)
        else:
            loaded_at = datetime.datetime.now(datetime.timezone.utc)

        same = (GameDataRelease.objects.filter(sha256=sha256) if sha256 else
                GameDataRelease.objects.filter(sha256='', release_date=release_date, commit=commit))
        existing = same.first()
        if existing:
            self.stdout.write(f'Already recorded (loaded {existing.loaded_at:%Y-%m-%d}): {existing}. Nothing changed.')
            return
        release = GameDataRelease.objects.create(
            loaded_at=loaded_at, release_date=release_date, commit=commit, sha256=sha256,
            source_url=options['url'].strip(), notes=options['notes'] or 'Recorded by record_takp_release.')
        self.stdout.write(self.style.SUCCESS(f'Recorded: {release} (loaded {loaded_at:%Y-%m-%d}).'))
