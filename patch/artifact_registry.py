"""
Registering source artifacts (patch.models.SourceArtifact): fetching a pinned address politely, recording what was
fetched, linking it to the message sources it provably is, and reading a file's facts from a local git clone for
the importer.

Only pinned public addresses are registered (patch.artifacts.parse_fetch_address), and only from the bytes they
return: the checksum and size recorded are those of the fetch, so anyone fetching the same address can check them.
"""
import datetime
import hashlib
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from django.utils.dateparse import parse_datetime

from .artifacts import (SAME_CAPTURE, SAME_FILE, SAME_FILE_ON_BRANCH, SAME_PAGE, address_match,
                        parse_fetch_address, raw_github_url, share_found)

# A generic client name: no person's or site's details go out with a request
USER_AGENT = 'source-artifact-check/1.0 (read-only checksum of a public file)'
PAUSE_SECONDS = 1.5  # between requests, to any host
RETRY_STATUSES = (429, 500, 502, 503, 504)
# A capture of a page supports a message only if at least this share of the message's text is in it
TEXT_FOUND_SHARE = 0.8


class FetchError(Exception):
    pass


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # a pinned address answers itself; a redirect means it isn't the address of these bytes


_opener = urllib.request.build_opener(_NoRedirects)
_last_request = [0.0]


def fetch(url: str, attempts: int = 5, timeout: int = 60) -> bytes:
    """
    The bytes at a pinned address, fetched sequentially with a pause before each request and a growing wait after
    a 429 or a server error. A redirect is an error: the address must return the bytes itself.
    """
    wait = 5.0
    for attempt in range(attempts):
        pause = PAUSE_SECONDS - (time.monotonic() - _last_request[0])
        if pause > 0:
            time.sleep(pause)
        _last_request[0] = time.monotonic()
        try:
            request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with _opener.open(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            if e.code in RETRY_STATUSES and attempt + 1 < attempts:
                time.sleep(wait)
                wait *= 2
                continue
            if 300 <= e.code < 400:
                raise FetchError(f'{url} redirects to {e.headers.get("Location")}: give that address instead')
            raise FetchError(f'{url}: HTTP {e.code}')
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt + 1 < attempts:
                time.sleep(wait)
                wait *= 2
                continue
            raise FetchError(f'{url}: {e}')
    raise FetchError(f'{url}: no answer')


def capture_time(timestamp: str) -> datetime.datetime:
    """An Internet Archive timestamp (14 digits, UTC) as a time."""
    return datetime.datetime.strptime(timestamp, '%Y%m%d%H%M%S').replace(tzinfo=datetime.timezone.utc)


# ---------------------------------------------------------------------------
# The manifest: the pinned addresses registered, one a line, kept with the code
# ---------------------------------------------------------------------------

MANIFEST = Path(__file__).resolve().parent / 'data' / 'source_artifacts.tsv'
MANIFEST_COLUMNS = ('fetch_url', 'sha256', 'size', 'dated', 'source', 'note')


@dataclass
class ManifestRow:
    fetch_url: str
    sha256: str
    size: int
    dated: datetime.datetime
    source: str = ''
    note: str = ''
    line: int = 0
    data: bytes | None = field(default=None, repr=False)  # the bytes, when they were fetched already

    def as_line(self) -> str:
        return '\t'.join([self.fetch_url, self.sha256, str(self.size), self.dated.isoformat(), self.source,
                          self.note]) + '\n'


def read_manifest(path: Path = MANIFEST) -> list[ManifestRow]:
    """
    The manifest's rows. Tab-separated, with a header line; lines starting with # are comments. dated is the
    commit's date for a repository file (ISO 8601 with its offset), the capture's time for a capture.
    """
    rows = []
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#') or line.startswith('fetch_url\t'):
            continue
        parts = line.split('\t')
        if len(parts) < 4:
            raise ValueError(f'{path.name} line {number}: expected {", ".join(MANIFEST_COLUMNS)}, tab-separated')
        parts += [''] * (len(MANIFEST_COLUMNS) - len(parts))
        fetch_url, sha256, size, dated, source, note = parts[:6]
        when = parse_datetime(dated)
        if when is None or when.tzinfo is None:
            raise ValueError(f'{path.name} line {number}: dated {dated!r} is not a time with its offset')
        parse_fetch_address(fetch_url)  # raises for an address that isn't pinned
        rows.append(ManifestRow(fetch_url, sha256, int(size), when, source, note, number))
    return rows


# ---------------------------------------------------------------------------
# Recording and linking
# ---------------------------------------------------------------------------

@dataclass
class Registered:
    artifact: object
    created: bool
    data: bytes | None = None          # the bytes fetched, for checking a page's text
    conflicts: list = field(default_factory=list)


def record(sha256: str, size: int, fetch_url: str, dated: datetime.datetime, source=None, note: str = '',
           data: bytes | None = None) -> Registered:
    """
    Create the record of these bytes, or find it. A record's facts are never replaced: the same bytes at another
    pinned address are noted on it (also_at), and a differing date or source is returned as a conflict.
    """
    from .models import SourceArtifact
    address = parse_fetch_address(fetch_url)
    artifact = SourceArtifact.objects.filter(sha256=sha256).first()
    if artifact is None:
        artifact = SourceArtifact(
            sha256=sha256, size=size, kind=address.kind, fetch_url=fetch_url, repository=address.repository,
            commit=address.commit, path=address.path, original_url=address.original_url,
            timestamp=address.timestamp, dated=dated, source=source, note=note)
        artifact.full_clean()
        artifact.save()
        return Registered(artifact, True, data)
    conflicts = []
    if artifact.size != size:
        conflicts.append(('size', artifact.size, size))
    if fetch_url != artifact.fetch_url and fetch_url not in artifact.also_at.split():
        artifact.also_at = '\n'.join([*artifact.also_at.split(), fetch_url])
        artifact.save(update_fields=['also_at'])
    elif fetch_url == artifact.fetch_url and artifact.dated != dated:
        conflicts.append(('dated', artifact.dated, dated))
    if source is not None and artifact.source_id and artifact.source_id != source.pk:
        conflicts.append(('source', artifact.source, source))
    elif source is not None and not artifact.source_id:
        artifact.source = source
        artifact.save(update_fields=['source'])
    return Registered(artifact, False, data, conflicts)


def link_sources(registered: list[Registered], write=print) -> int:
    """
    Link each artifact to every message source whose address names it exactly (patch.artifacts.address_match),
    when the match proves it: the same file at the commit, or the same capture, at once; the same file on a branch
    only if the branch's file now has these bytes (fetched to check); a capture of the page only if the message's
    text is found in it (TEXT_FOUND_SHARE). Links are only added, never removed. Returns how many were added.
    """
    from .models import PatchSource
    sources = list(PatchSource.objects.exclude(url='').select_related('patch_message'))
    branch_bytes = {}
    added = 0
    for entry in registered:
        artifact = entry.artifact
        linked = set(artifact.copies.values_list('pk', flat=True))
        for source in sources:
            if source.pk in linked:
                continue
            match = address_match(artifact, source.url)
            if match is None:
                continue
            how, ref = match
            evidence = ''
            if how == SAME_FILE_ON_BRANCH:
                key = (artifact.repository, ref, artifact.path)
                if key not in branch_bytes:
                    try:
                        branch_bytes[key] = hashlib.sha256(fetch(raw_github_url(*key))).hexdigest()
                    except FetchError as e:
                        write(f'  not linked: {e}')
                        branch_bytes[key] = ''
                if branch_bytes[key] != artifact.sha256:
                    write(f'  not linked, {source.patch_message.slug}: {ref} has other bytes now ({source.url})')
                    continue
                evidence = f'the file on {ref} has these bytes'
            elif how == SAME_PAGE:
                if entry.data is None:
                    continue  # the capture's text can only be checked with its bytes
                share = share_found(source.patch_message.body_plaintext or '', entry.data)
                if share < TEXT_FOUND_SHARE:
                    if share > 0.05:
                        write(f'  not linked, {source.patch_message.slug}: {share:.0%} of its text is in '
                              f'{artifact.fetch_url}')
                    continue
                evidence = f'{share:.0%} of the text found'
            elif how == SAME_CAPTURE:
                evidence = 'the same capture'
            elif how == SAME_FILE:
                evidence = 'the same commit'
            artifact.copies.add(source)
            linked.add(source.pk)
            added += 1
            write(f'  linked {source.patch_message.slug} ({source.name}): {evidence}')
    return added


# ---------------------------------------------------------------------------
# A file in a local git clone, for the importer
# ---------------------------------------------------------------------------

def _git(clone: Path, *args) -> str:
    return subprocess.run(['git', '-C', str(clone), *args], check=True, capture_output=True, text=True,
                          timeout=60).stdout.strip()


def github_repository(remote: str) -> str:
    """owner/name from a GitHub remote address (https or ssh form), or ''."""
    remote = remote.strip().removesuffix('.git')
    for prefix in ('https://github.com/', 'http://github.com/', 'git@github.com:', 'ssh://git@github.com/'):
        if remote.startswith(prefix):
            parts = remote[len(prefix):].split('/')
            if len(parts) == 2 and all(parts):
                return '/'.join(parts)
    return ''


def git_file_facts(path: Path) -> dict:
    """
    What a local clone says about one of its files, for registering it without fetching: the GitHub repository
    (from the origin remote), the commit that last changed the file, that commit's date, and whether the file on
    disk has exactly the bytes committed and the commit is on a branch of origin (so the pinned raw address
    returns these bytes). Returns {'problem': why} when any of that doesn't hold.
    """
    path = path.resolve()
    clone = path.parent
    try:
        top = Path(_git(clone, 'rev-parse', '--show-toplevel'))
        relative = path.relative_to(top).as_posix()
        repository = github_repository(_git(top, 'remote', 'get-url', 'origin'))
        if not repository:
            return {'problem': 'its clone has no GitHub origin'}
        line = _git(top, 'log', '-1', '--format=%H %cI', '--', relative)
        if not line:
            return {'problem': 'it is not committed'}
        commit, dated = line.split(' ', 1)
        committed = _git(top, 'rev-parse', f'{commit}:{relative}')
        on_disk = _git(top, 'hash-object', '--', relative)
        if committed != on_disk:
            return {'problem': 'the file on disk differs from the commit'}
        if not _git(top, 'branch', '-r', '--contains', commit):
            return {'problem': f'commit {commit[:12]} is not on a branch of origin (not pushed?)'}
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError, ValueError) as e:
        return {'problem': f'git could not read it ({e.__class__.__name__})'}
    return {'repository': repository, 'commit': commit, 'path': relative, 'dated': parse_datetime(dated),
            'fetch_url': raw_github_url(repository, commit, relative)}
