"""
Management command: register_artifacts

Registers source artifacts (patch.models.SourceArtifact): files anyone can fetch byte for byte from a pinned public
address. Each address in the manifest (patch/data/source_artifacts.tsv) is fetched, politely and one at a time;
its bytes must have the checksum and size the manifest gives, and then it is recorded (or found already
recorded) and linked to the message sources it provably is. Nothing is stored but the record: the file itself is
never kept or served.

Usage:
    python manage.py register_artifacts                  # every address in the manifest
    python manage.py register_artifacts --dry-run        # fetch and check everything, record nothing
    python manage.py register_artifacts --add URL [--source NAME] [--dated ISO] [--note TEXT]
        # fetch one more pinned address, add it to the manifest and register it. A capture's date comes from its
        # timestamp; a repository file needs --dated, its commit's date (git log -1 --format=%cI <commit>).

Pinned addresses are of two forms only: https://raw.githubusercontent.com/<owner>/<repo>/<40-hex commit>/<path>,
and https://web.archive.org/web/<14-digit timestamp>id_/<address captured>. A redirect is an error: give the
address it redirects to. New records are private (staff only) until published in the admin.

It can run anywhere with network access, since every file is fetched from its public address; on production it
makes one request per address (about 1.5 seconds apart), plus one per branch file it checks.
"""
import datetime
import hashlib

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from patch.artifact_registry import (MANIFEST, FetchError, ManifestRow, capture_time, fetch, link_sources,
                                     read_manifest, record)
from patch.artifacts import WAYBACK, parse_fetch_address
from patch.models import SourceProfile


class Command(BaseCommand):
    help = 'Register pinned public files as source artifacts: fetch each, check its checksum, record and link it'

    def add_arguments(self, parser):
        parser.add_argument('--manifest', default=str(MANIFEST), help='The manifest to read (default: %(default)s)')
        parser.add_argument('--add', default='', help='Fetch one more pinned address and add it to the manifest')
        parser.add_argument('--source', default='', help="With --add: the source profile it is a copy from")
        parser.add_argument('--dated', default='', help="With --add for a repository file: the commit's date")
        parser.add_argument('--note', default='', help='With --add: a one-line note')
        parser.add_argument('--dry-run', action='store_true', help='Fetch and check, then record nothing')

    def handle(self, *args, **options):
        from pathlib import Path
        manifest = Path(options['manifest'])
        try:
            rows = read_manifest(manifest) if manifest.exists() else []
        except ValueError as e:
            raise CommandError(str(e))
        if options['add']:
            rows = [self.added_row(options, manifest, rows)]
        if not rows:
            raise CommandError(f'No addresses in {manifest}.')

        profiles = {}
        registered, failed = [], 0
        with transaction.atomic():
            for row in rows:
                source = self.profile(row.source, profiles)
                try:
                    data = row.data if row.data is not None else fetch(row.fetch_url)
                except FetchError as e:
                    self.stderr.write(f'line {row.line}: {e}')
                    failed += 1
                    continue
                sha256, size = hashlib.sha256(data).hexdigest(), len(data)
                if (sha256, size) != (row.sha256, row.size):
                    self.stderr.write(f'line {row.line}: {row.fetch_url} now gives {sha256} ({size} bytes), not '
                                      f'{row.sha256} ({row.size} bytes); not recorded')
                    failed += 1
                    continue
                entry = record(sha256, size, row.fetch_url, row.dated, source, row.note, data)
                for name, recorded, given in entry.conflicts:
                    self.stderr.write(f'line {row.line}: {name} is recorded as {recorded!r}; not replaced with '
                                      f'{given!r}')
                self.stdout.write(f'{"added" if entry.created else "known"}  {sha256}  {row.fetch_url}')
                registered.append(entry)
            linked = link_sources(registered, self.stdout.write)
            if options['dry_run']:
                transaction.set_rollback(True)
        new = sum(entry.created for entry in registered)
        verb = 'Would add' if options['dry_run'] else 'Added'
        self.stdout.write(f'{verb} {new}, already registered {len(registered) - new}, failed {failed}, '
                          f'sources linked {linked}.')
        if failed:
            raise CommandError(f'{failed} address(es) could not be registered; see above.', returncode=1)

    def profile(self, name: str, cache: dict):
        if not name:
            return None
        if name not in cache:
            cache[name] = SourceProfile.objects.filter(Q(name=name) | Q(key=name)).first()
            if cache[name] is None:
                raise CommandError(f'No source profile is named or keyed {name!r}.')
        return cache[name]

    def added_row(self, options, manifest, rows) -> ManifestRow:
        """Fetch the address given with --add, and write its line to the manifest (unless a dry run)."""
        url = options['add'].strip()
        try:
            address = parse_fetch_address(url)
        except ValueError as e:
            raise CommandError(str(e))
        if any(row.fetch_url == url for row in rows):
            raise CommandError(f'{url} is in the manifest already: run without --add.')
        if address.kind == WAYBACK:
            dated = capture_time(address.timestamp)
        else:
            try:
                dated = datetime.datetime.fromisoformat(options['dated'])
            except ValueError:
                raise CommandError("A repository file needs --dated, its commit's date with its offset "
                                   "(git log -1 --format=%cI <commit>).")
            if dated.tzinfo is None:
                raise CommandError('--dated needs its offset, as git log --format=%cI gives it.')
        self.profile(options['source'], {})
        try:
            data = fetch(url)
        except FetchError as e:
            raise CommandError(str(e))
        row = ManifestRow(url, hashlib.sha256(data).hexdigest(), len(data), dated, options['source'],
                          options['note'].replace('\t', ' ').strip(), line=0, data=data)
        if not options['dry_run']:
            with manifest.open('a', encoding='utf-8') as out:
                out.write(row.as_line())
            self.stdout.write(f'Added to {manifest.name}: {row.as_line().strip()}')
        return row
