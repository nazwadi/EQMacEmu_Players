"""
Management command: import_patches

Loads EverQuest patch messages from the patcheq text archive, which keeps one file per half year
(patches-1999.txt, patches-2000-1.txt, patches-2000-2.txt, ...), into PatchMessage.

Usage:
    python manage.py import_patches /path/to/patcheq                     # every patches-YYYY[-N].txt in the folder
    python manage.py import_patches /path/to/patcheq/patches-2000-1.txt  # one file
    python manage.py import_patches /path/to/patcheq --dry-run           # run the import, then roll it back
    python manage.py import_patches /path/to/patcheq --clear             # delete every patch message first

An import only adds messages. A message already on the site is left alone, even when the archive has
since given it a different date or text: those are listed for review in the admin instead, because
overwriting them would lose admin edits and the tags and patch history attached to them.
Added messages are tagged from their words, as patch/tagging.py describes.

Each file read is registered as a source artifact (its SHA-256, and the pinned GitHub address of the commit that
last changed it) when it is committed as it is on disk in a clone of a GitHub repository, and each message added
records the file it was read from (MessageImport). A file that can't be pinned is read all the same; its checksum
is printed.
"""
import calendar
import codecs
import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone as django_timezone

from patch.artifact_registry import git_file_facts, record
from patch.models import MessageImport, PatchMessage, PatchSlugRedirect, PatchSource
from patch.tagging import autotag
from patch.utils import date_slug, source_name_for, title_from_header

# ---------------------------------------------------------------------------
# Patch type classification
# ---------------------------------------------------------------------------

_HOTFIX_RE = re.compile(r'hot\s*fix', re.IGNORECASE)
_PRESS_RE = re.compile(r'press release', re.IGNORECASE)
_NEWS_RE = re.compile(r'news bit|terrorist attack|follow.up|news story', re.IGNORECASE)


def classify_patch_type(title: str) -> str:
    """
    A first guess at a new message's type from its title: hotfix, press release, news or (otherwise) patch.

    It never gives change_notice or developer_post. Whether a message is one of those depends on what its text
    states (see COLLECTION_RULE in patch/models.py), which a title can't show, so they are set by hand in the
    admin after reading the message. A message guessed as news or press release is context, and isn't tagged.
    """
    if _HOTFIX_RE.search(title):
        return 'hotfix'
    if _PRESS_RE.search(title):
        return 'press_release'
    if _NEWS_RE.search(title):
        return 'news'
    return 'patch'


# ---------------------------------------------------------------------------
# Expansion assignment
# ---------------------------------------------------------------------------

# Each expansion's release date, in order: a patch belongs to the latest expansion released on or before its date
EXPANSION_RELEASES = [
    (date(1999, 3, 16), 'classic'),
    (date(2000, 4, 24), 'kunark'),
    (date(2000, 12, 5), 'velious'),
    (date(2001, 12, 4), 'luclin'),
    (date(2002, 10, 22), 'pop'),
    (date(2003, 2, 24), 'ykesha'),  # the archive's February 24, 2003 message announces it
    (date(2003, 9, 9), 'ldon'),
    (date(2004, 2, 10), 'gates'),
    (date(2004, 9, 14), 'omens'),
    (date(2005, 2, 15), 'dragons'),
    (date(2005, 9, 13), 'dod'),
    (date(2006, 2, 21), 'por'),
    (date(2006, 9, 19), 'tss'),
    (date(2007, 2, 13), 'tbs'),
    (date(2007, 11, 13), 'sof'),
    (date(2008, 10, 21), 'sod'),
    (date(2009, 12, 15), 'underfoot'),
    (date(2010, 10, 12), 'hot'),
    (date(2011, 11, 15), 'voa'),
    (date(2012, 11, 28), 'rof'),
    (date(2013, 10, 8), 'cotf'),
    (date(2014, 10, 28), 'tds'),
    (date(2015, 11, 18), 'tbm'),
    (date(2016, 11, 16), 'eok'),
    (date(2017, 12, 12), 'ros'),
    (date(2018, 12, 11), 'tbl'),
    (date(2019, 12, 18), 'tov'),
    (date(2020, 12, 8), 'cov'),  # launch notes: "Claws of Veeshan is now available"
    (date(2021, 12, 7), 'tol'),
    # The four below are from their launch-day notes on the EverQuest forums: "Welcome to EverQuest: <name>, the
    # 29th (30th, 31st, 32nd) expansion for EverQuest!"
    (date(2022, 12, 6), 'nos'),
    (date(2023, 12, 5), 'ls'),
    (date(2024, 12, 3), 'tob'),
    (date(2025, 12, 2), 'sor'),
]


def get_expansion(patch_date: datetime | None) -> str | None:
    if not patch_date:
        return None
    current = 'beta'  # messages from before launch (March 16, 1999) are the beta's
    for released, expansion in EXPANSION_RELEASES:
        if patch_date.date() < released:
            break
        current = expansion
    return current


# ---------------------------------------------------------------------------
# Reading the archive files
# ---------------------------------------------------------------------------

# patches-1999.txt, patches-2000-1.txt, ... The combined and beta files don't match and are skipped.
ARCHIVE_FILE_RE = re.compile(r'^patches-(\d{4})(?:-(\d))?\.txt$')

# A message is a header line between two dashed rules, ended by a dotted rule (or the next header)
_RULE_RE = re.compile(r'^-{10,}\s*$')
_END_RE = re.compile(r'^\s*\.{10,}\s*$')
_SOURCE_RE = re.compile(r'^Source:\s*(\S+)\s*$', re.IGNORECASE)


def decode_line(raw: bytes) -> str:
    """
    One line of an archive file as text.

    The files were pasted together from several sites, so encodings are mixed even within one file:
    mostly UTF-8 or Windows-1252. Decoding a whole file one way garbles the rest (Windows-1252 curly
    quotes read as Latin-1 become invisible control characters), so each line is decoded on its own.
    """
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode('cp1252')
    except UnicodeDecodeError:  # one of the five bytes Windows-1252 leaves undefined
        return raw.decode('latin-1')


def read_lines(path: Path) -> list[str]:
    raw = path.read_bytes()
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8):]
    return [decode_line(line.rstrip(b'\r')) for line in raw.split(b'\n')]


def split_blocks(lines: list[str]) -> list[tuple[str, str]]:
    """
    The (header, body) of each message in an archive file.

    The header box is a dashed rule, the header line, and a dashed rule. From 2016 the box also holds the
    message's "Source:" line, which goes to the front of the body, where earlier files put it.
    """
    def header_end(i):
        """The index of the closing rule when a header box starts at line i, else None."""
        if not (_RULE_RE.match(lines[i]) and i + 2 < len(lines) and lines[i + 1].strip()):
            return None
        if _RULE_RE.match(lines[i + 2]):
            return i + 2
        if _SOURCE_RE.match(lines[i + 2].strip()) and i + 3 < len(lines) and _RULE_RE.match(lines[i + 3]):
            return i + 3
        return None

    blocks = []
    i = 0
    while i < len(lines):
        end = header_end(i)
        if end is None:
            i += 1
            continue
        header, body = lines[i + 1].strip(), lines[i + 2:end]
        i = end + 1
        while i < len(lines) and not _END_RE.match(lines[i]) and header_end(i) is None:
            body.append(lines[i])
            i += 1
        blocks.append((header, '\n'.join(body).strip()))
    return blocks


# ---------------------------------------------------------------------------
# Header dates
# ---------------------------------------------------------------------------

MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
MONTHS['dcember'] = 12  # typo present in the archive

_MONTH_PAT = '|'.join(sorted(MONTHS, key=len, reverse=True))
_DATE_RE = re.compile(
    rf'\b(?P<month>{_MONTH_PAT})\s+(?P<daypart>(?P<day>\d{{1,2}})(?:st|nd|rd|th)?)\b'
    r'(?:,?\s+(?P<year>\d{4}))?'
    r'(?:,?\s+(?:(?P<hour>\d{1,2}):(?P<minute>\d{2})\s*(?P<ampm>[ap])\.?m\.?|(?P<word>noon|midnight)))?',
    re.IGNORECASE,
)


def parse_header(header: str, file_year: int | None) -> tuple[str, datetime | None]:
    """
    The title and date of a message from its header line.

    Some 1999–2000 headers leave out the year ("April 14th, Noon"); it comes from the file name. The title
    writes the date as "Month D, YYYY" (patch.utils.title_from_header), so it still says when the message
    is from; the header line itself is kept as written.

    Header times are as written, which in the archive is Pacific time. They are stored as UTC for now,
    matching the messages imported before.
    """
    m = _DATE_RE.search(header)
    if not m:
        return header, None
    year = int(m['year']) if m['year'] else file_year
    if year is None:
        return header, None
    month = MONTHS[m['month'].lower()]
    if m['word']:
        hour, minute = (12, 0) if m['word'].lower() == 'noon' else (0, 0)
    elif m['hour']:
        hour, minute = int(m['hour']) % 12 + (12 if m['ampm'].lower() == 'p' else 0), int(m['minute'])
    else:
        hour, minute = 0, 0
    try:
        patch_date = datetime(year, month, int(m['day']), hour, minute, tzinfo=timezone.utc)
    except ValueError:
        return header, None

    return title_from_header(header, patch_date.date()), patch_date


@dataclass
class ArchiveMessage:
    file: str
    header: str
    title: str
    patch_date: datetime | None
    body: str
    source_url: str | None


def parse_file(path: Path) -> list[ArchiveMessage]:
    """Every message in one archive file, in file order."""
    m = ARCHIVE_FILE_RE.match(path.name)
    file_year = int(m.group(1)) if m else None
    messages = []
    for header, body in split_blocks(read_lines(path)):
        source_url = None
        first_line, _, rest = body.partition('\n')
        if source := _SOURCE_RE.match(first_line.strip()):
            source_url, body = source.group(1), rest.strip()
        title, patch_date = parse_header(header, file_year)
        messages.append(ArchiveMessage(path.name, header, title, patch_date, body, source_url))
    return messages


def archive_files(source: Path) -> list[Path]:
    """The archive's half-year files in date order, or the one file given."""
    if source.is_file():
        return [source]
    files = []
    for path in source.iterdir():
        if m := ARCHIVE_FILE_RE.match(path.name):
            files.append(((int(m.group(1)), int(m.group(2) or 0)), path))
    return [path for _, path in sorted(files)]


# ---------------------------------------------------------------------------
# Matching against messages already imported
# ---------------------------------------------------------------------------

# Messages already on the site are recognised by their text, not their title or date: the archive has
# re-dated some messages and retitled others since they were first imported.
MATCH_WINDOW_DAYS = 31  # only compare messages dated within a month of each other
NEAR_MATCH_CHARS = 200  # a message whose opening this long appears in another is a revision of it
# Messages from an earlier import start with their header line ("1/05/99 12:30pm", "April 6, 1999  News
# Bit from John Smedley"), which the archive keeps out of the body. Up to this many letters and digits
# in front of the text still count as the same message.
HEADER_CHARS = 60
MIN_HEADED_MATCH_CHARS = 40  # shorter texts must match exactly, so a short message can't match any ending
# Patches a week apart can open with the same announcement, so a revision must also share most of its
# text: this share of the shorter text's pieces must appear in the longer.
REVISION_OVERLAP = 0.5
OVERLAP_PIECE_CHARS = 30


def text_key(text: str) -> str:
    """Text reduced to letters and digits, so punctuation, encoding damage and line wrapping don't matter."""
    return re.sub(r'[^a-z0-9]+', '', (text or '').lower())


def overlap(a: str, b: str) -> float:
    """The share of the shorter text's 30-character pieces that appear in the longer text."""
    short, long = sorted((a, b), key=len)
    size = OVERLAP_PIECE_CHARS
    pieces = [short[i:i + size] for i in range(0, len(short) - size + 1, size)]
    return sum(piece in long for piece in pieces) / len(pieces) if pieces else 0.0


@dataclass
class KnownMessage:
    title: str
    patch_date: datetime
    key: str
    added_now: bool = False  # added by this import, so a match is a duplicate within the archive


def find_match(key: str, patch_date: datetime, known: list[KnownMessage]) -> tuple[str | None, KnownMessage | None]:
    """
    ('same', message) when a known message has this text, perhaps after its header line;
    ('revised', message) when one is an earlier or later version of it (they open alike and share most
    of their text); else (None, None).
    """
    nearby = [k for k in known if abs((k.patch_date.date() - patch_date.date()).days) <= MATCH_WINDOW_DAYS]
    for k in nearby:
        if k.key == key:
            return 'same', k
    if len(key) >= MIN_HEADED_MATCH_CHARS:
        for k in nearby:
            if k.key.endswith(key) and len(k.key) - len(key) <= HEADER_CHARS:
                return 'same', k
    if len(key) >= NEAR_MATCH_CHARS:
        for k in nearby:
            if (len(k.key) >= NEAR_MATCH_CHARS
                    and (k.key[:NEAR_MATCH_CHARS] in key or key[:NEAR_MATCH_CHARS] in k.key)
                    and overlap(key, k.key) >= REVISION_OVERLAP):
                return 'revised', k
    return None, None


def same_day(site_date: datetime, archive_date: datetime) -> bool:
    """
    Whether a message on the site is dated the same day as in the archive. This import stores the
    archive's date and time as written, but an earlier import read them as the site's local time and
    stored them converted to UTC, which moves an evening message to the next day.
    """
    day = archive_date.date()
    return site_date.date() == day or django_timezone.localtime(site_date).date() == day


def unique_title(title: str, taken: set[str]) -> str:
    """title, or title with " (n)" for the first n from 2 that isn't taken yet (taken holds lowercase titles)."""
    candidate, n = title, 2
    while candidate.lower() in taken:
        candidate, n = f'{title} ({n})', n + 1
    taken.add(candidate.lower())
    return candidate


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------

class Command(BaseCommand):
    help = 'Import EverQuest patch messages from the patcheq text archive into PatchMessage'

    def add_arguments(self, parser):
        parser.add_argument('source', help='The patcheq folder (every patches-YYYY[-N].txt in it), or one file')
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run the whole import against the database, report it, then roll it back',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Delete every existing patch message first, with its comments, tags and patch history links',
        )

    def handle(self, *args, **options):
        source = Path(options['source'])
        if not source.exists():
            raise CommandError(f'Not found: {source}')
        files = archive_files(source)
        if not files:
            raise CommandError(f'No patches-YYYY[-N].txt files in {source}')

        messages = [message for path in files for message in parse_file(path)]
        self.stdout.write(f'Read {len(messages)} messages from {len(files)} file(s).')

        with transaction.atomic():
            artifacts = self.register_files(files)
            self.import_messages(messages, options['clear'], artifacts)
            if options['dry_run']:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('Dry run: rolled back, nothing was saved.'))

    def register_files(self, files: list[Path]) -> dict:
        """
        Register each archive file read as a source artifact (patch.models.SourceArtifact), from the local clone
        it is in: its SHA-256 and size, and the pinned raw.githubusercontent.com address of the commit that last
        changed it, which serves exactly these bytes. A file that isn't committed as it is on disk, or whose commit
        isn't on a branch of its GitHub origin, can't be fetched by anyone else, so it isn't registered; its
        checksum is printed instead. Returns the artifact of each file registered, by file name.
        """
        artifacts = {}
        for path in files:
            data = path.read_bytes()
            sha256 = hashlib.sha256(data).hexdigest()
            facts = git_file_facts(path)
            if 'problem' in facts:
                self.stdout.write(self.style.WARNING(
                    f'{path.name}: SHA-256 {sha256}; not registered as a source file: {facts["problem"]}.'))
                continue
            entry = record(sha256, len(data), facts['fetch_url'], facts['dated'])
            for name, recorded, given in entry.conflicts:
                self.stdout.write(self.style.WARNING(f'{path.name}: {name} is recorded as {recorded!r}, not {given!r}.'))
            artifacts[path.name] = entry.artifact
            self.stdout.write(f'{path.name}: SHA-256 {sha256}, {facts["repository"]} at {facts["commit"][:12]}'
                              f'{" (newly registered)" if entry.created else ""}')
        return artifacts

    def import_messages(self, messages: list[ArchiveMessage], clear: bool, artifacts: dict | None = None):
        artifacts = artifacts or {}
        if clear:
            deleted, _ = PatchMessage.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Deleted {deleted} rows (patch messages and what was attached to them).'))

        existing = list(PatchMessage.objects.only('title', 'slug', 'patch_date', 'patch_number_this_date', 'body_plaintext'))
        known = [KnownMessage(p.title, p.patch_date, text_key(p.body_plaintext)) for p in existing]
        titles = {p.title.lower() for p in existing}
        # An address once used stays with its message (as a redirect), so it is never given out again
        slugs = {p.slug for p in existing} | set(PatchSlugRedirect.objects.values_list('old_slug', flat=True))
        last_number = {}  # the last patch_number_this_date used on each day
        for p in existing:
            day = p.patch_date.astimezone(timezone.utc).date()
            last_number[day] = max(last_number.get(day, 0), p.patch_number_this_date)

        created, unchanged, redated, revised, duplicates, unparsed = [], 0, [], [], [], []
        for message in messages:
            label = f'{message.file}: {message.header!r}'
            if message.patch_date is None:
                unparsed.append(label)
                continue

            key = text_key(message.body)
            kind, match = find_match(key, message.patch_date, known)
            if kind == 'same':
                if match.added_now:
                    duplicates.append(f'{label} repeats {match.title!r}')
                elif same_day(match.patch_date, message.patch_date):
                    unchanged += 1
                else:
                    redated.append(f'{label} is on the site as {match.title!r}')
                continue
            if kind == 'revised':
                revised.append(f'{label} is a different version of {match.title!r}')
                continue

            day = message.patch_date.date()
            # The next number that day whose address is free: numbers are never reused, so a message found
            # later for a day gets the next one even if it came earlier in the day
            number = last_number.get(day, 0) + 1
            while date_slug(day, number) in slugs:
                number += 1
            last_number[day] = number
            slugs.add(date_slug(day, number))
            title = unique_title(message.title, titles)
            added = PatchMessage.objects.create(
                title=title,
                header=message.header,
                slug=date_slug(day, number),
                body_plaintext=message.body,
                patch_date=message.patch_date,
                patch_number_this_date=number,
                patch_year=message.patch_date.year,
                patch_type=classify_patch_type(title),
                expansion=get_expansion(message.patch_date),
                source_notes=message.source_url or f'EverQuest live patch archive, {message.file}',
            )
            if message.source_url:
                PatchSource.objects.create(patch_message=added, name=source_name_for(message.source_url),
                                           url=message.source_url)
            if message.file in artifacts:  # which file, at which commit, the text was read from
                MessageImport.objects.create(artifact=artifacts[message.file], patch_message=added)
            autotag([added])
            known.append(KnownMessage(title, message.patch_date, key, added_now=True))
            created.append(f'{day}  {title!r}  ({message.file})')

        self.report('Added', created)
        self.report('Same text as a message on the site, but dated differently (not added; check which date is right)', redated)
        self.report('A different version of a message on the site (not added; compare them in the admin)', revised)
        self.report('Repeats a message added earlier in this import (not added)', duplicates)
        self.report('No date in the header (not added)', unparsed)
        self.stdout.write(self.style.SUCCESS(
            f'{len(created)} added, {unchanged} already on the site, {len(redated)} dated differently, '
            f'{len(revised)} revised, {len(duplicates)} repeated, {len(unparsed)} without a date.'
        ))

    def report(self, heading: str, lines: list[str]):
        if not lines:
            return
        self.stdout.write(f'\n{heading}: {len(lines)}')
        for line in lines:
            self.stdout.write(f'  {line}')
        self.stdout.write('')
