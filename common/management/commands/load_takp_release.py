"""
Replace the game database's content (items, NPCs, spawns, loot, zones, spells, recipes, factions...) with a TAKP
database release, keeping player, login server and server-settings data.

A TAKP release (EQMacEmu/Server, utils/sql/database_full/alkabor_latest.zip) has four parts: the content dump
(alkabor_<date>.sql), player tables, login tables and data tables (rules, variables, launcher), plus
drop_system.sql. This does TAKP's documented upgrade, "source drop_system.sql; source alkabor_<date>.sql", which
replaces the content tables and leaves every other table alone, with checks around it:

  1. Safety: drop_system.sql holds only DROP TABLE IF EXISTS lines, for tables the content dump creates; the dump
     creates and fills only those; and none of them is a character, account, login or server-settings table, by the
     TAKP server's own lists (PROTECTED_TABLES), the release's other parts, table names, and, in this database, any
     column tying rows to a character or account. Otherwise nothing is done.
  2. Schema: every column the site's game models read exists in the release's tables.
  3. Links: the site's own records that store a game ID (item, NPC and spell pages, quest rewards, best-in-slot
     lists, DKP, wishlists, patch-history links, zone pages) are checked against the release; IDs it lacks are listed.
  4. Backup: the current content tables are dumped to a gzipped SQL file, the restore file.
  5. Apply: drop_system.sql, then the content dump, with the mysql/mariadb client.
  6. Verify: every protected table has the row count and checksum it had before (custom character titles, which
     the game server writes into the content table titles, are kept and put back), the game models match the tables
     (check_db_schema), the links are checked again, and the cache is cleared (the zone pages' cached game data,
     zones/reference.py, with it; their keys also follow the tables' creation times, so a release loaded another way
     shows within a minute).
  7. Record: the release is saved in the site's database (zones.GameDataRelease: its date, from the content dump's
     name, the zip's SHA-256, and the Server commit and download address when given), so the zone pages' downloads
     can name it. A release loaded another way is recorded with `manage.py record_takp_release`.

Usage:
    python manage.py load_takp_release path/to/alkabor_latest.zip --check   # steps 1-3 only, changes nothing
    python manage.py load_takp_release path/to/alkabor_latest.zip --apply   # all steps; asks to confirm
    python manage.py load_takp_release alkabor_latest.zip --apply --commit 15e39a3 --source-url <where it came from>

Stop the game server (world and zones) first if one uses this database. To undo, load the backup file:
    gunzip -c <backup>.sql.gz | mariadb -u <user> -p <game database>
"""
import datetime
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, router

GAME_DB = 'game_database'

# Site records that store a game ID: (label, model, field, game table, game column)
SITE_LINKS = [
    ('Item expansions', 'items.ItemExpansion', 'item_id', 'items', 'id'),
    ('Best-in-slot entries', 'items.BISEntry', 'item_id', 'items', 'id'),
    ('Item patch history', 'items.ItemPatchHistory', 'item_id', 'items', 'id'),
    ('NPC pages', 'npcs.NpcPage', 'npc_id', 'npc_types', 'id'),
    ('NPC patch history', 'npcs.NPCPatchHistory', 'npc_id', 'npc_types', 'id'),
    ('Quest item rewards', 'quests.ItemReward', 'item_id', 'items', 'id'),
    ('Quest spell rewards', 'quests.SpellReward', 'spell_id', 'spells_new', 'id'),
    ('Spell expansions', 'spells.SpellExpansion', 'id', 'spells_new', 'id'),
    ('Spell patch history', 'spells.SpellPatchHistory', 'spell_id', 'spells_new', 'id'),
    ('Zone pages', 'zones.ZonePage', 'short_name', 'zone', 'short_name'),
    ('Zone patch history', 'zones.ZonePatchHistory', 'zone_short_name', 'zone', 'short_name'),
    ('Zone guides', 'zones.ZoneGuide', 'short_name', 'zone', 'short_name'),
    ('Zone experience modifiers', 'zones.ZoneExperienceModifier', 'zone_short_name', 'zone', 'short_name'),
    ('DKP mobs', 'dkp.Mob', 'npc_id', 'npc_types', 'id'),
    ('DKP transactions', 'dkp.DKPTransaction', 'item_id', 'items', 'id'),
    ('DKP auctions', 'dkp.Auction', 'item_id', 'items', 'id'),
    ('Magelo wishlists', 'magelo.WishlistEntry', 'item_id', 'items', 'id'),
]

# Tables that hold characters, accounts and what belongs to them, which a release must never drop or fill. From
# the TAKP server's own lists (EQMacEmu/Server common/database_schema.h at 8ee65d0: GetCharacterTables,
# GetPlayerTables, GetLoginTables, GetVersionTables), kept here because a site operator may not have the server
# source. The release's own player, login and data parts, and the name patterns below, are protected as well.
PROTECTED_TABLES = {
    # GetCharacterTables: each character's own rows (the server deletes these when a character is deleted)
    'character_alternate_abilities', 'character_bind', 'character_buffs', 'character_corpses', 'character_currency',
    'character_data', 'character_faction_values', 'character_inventory', 'character_keyring', 'character_languages',
    'character_memmed_spells', 'character_pet_buffs', 'character_pet_info', 'character_pet_inventory',
    'character_skills', 'character_spells', 'character_timers', 'character_zone_flags', 'data_buckets', 'friends',
    'guild_members', 'guilds', 'mail', 'player_titlesets', 'quest_globals', 'trader',
    # GetPlayerTables: accounts and the rest of player data (titles is handled apart: see TABLES_WITH_PLAYER_ROWS)
    'account', 'account_ip', 'account_flags', 'character_consent', 'character_corpse_items',
    'character_corpse_items_backup', 'character_corpses_backup', 'character_lookup', 'character_soulmarks',
    'discovered_items', 'guild_ranks', 'petitions', 'spell_buckets', 'spell_globals',
    # GetLoginTables (EQEmu-style names) and the TAKP login server's tables, in case they share this database
    'login_accounts', 'login_api_tokens', 'login_server_admins', 'login_server_list_types', 'login_world_servers',
    'tblLoginServerAccounts', 'tblServerAdminRegistration', 'tblServerListType', 'tblWorldServerRegistration',
    'tblaccountaccesslog',
    # GetVersionTables
    'client_version', 'db_version',
}
PROTECTED_NAME = re.compile(
    r'^(account|character_|guild|player_|qs_|corpse|petition|login_|tbl|webdata_|raid_|group_|friends|mail$|'
    r'trader|quest_globals|spell_globals|spell_buckets|data_buckets|discovered_items|respawn_times|banned_ips|gm_ips)',
    re.I)
# Column names that tie a row to a character or an account (database_schema.h's character ID columns, less the
# generic "id", and the account columns)
PLAYER_COLUMNS = {'char_id', 'charid', 'character_id', 'account_id', 'accountid', 'acctid', 'lsaccount_id'}
# Content tables that the game server also writes player rows into: {table: column}. Those rows are kept across the
# load. titles: zone/titles.cpp inserts a character's custom prefix or suffix with its char_id, and
# common/database.cpp deletes them with the character; the release ships titles without them.
TABLES_WITH_PLAYER_ROWS = {'titles': 'char_id'}

# Statements a content dump may contain, at the start of a line
ALLOWED_STATEMENTS = ('CREATE TABLE', 'INSERT INTO', 'LOCK TABLES', 'UNLOCK TABLES', '/*!', '--', 'SET ', ')', '  ')

CREATE_RE = re.compile(r'^CREATE TABLE `([^`]+)` \((.*?)^\)', re.M | re.S)
INSERT_RE = re.compile(r'^INSERT INTO `([^`]+)` VALUES (.*);$', re.M)
DROP_RE = re.compile(r'^DROP TABLE IF EXISTS `?(\w+)`?;', re.M | re.I)
TOKEN_RE = re.compile(r"'(?:[^'\\]|\\.|'')*'|[^,()']+|[(),]")
RELEASE_DATE_RE = re.compile(r'alkabor_(\d{4})-?(\d{2})-?(\d{2})')


class Release:
    """A TAKP release's parts, read from its folder."""

    def __init__(self, folder: Path):
        def part(prefix):
            found = sorted(folder.glob(f'{prefix}*.sql'))
            if len(found) != 1:
                raise CommandError(f'Expected one {prefix}*.sql in {folder}, found {len(found)}.')
            return found[0]
        self.folder = folder
        self.content = part('alkabor_')
        self.drop = folder / 'drop_system.sql'
        if not self.drop.exists():
            raise CommandError(f'No drop_system.sql in {folder}.')
        self.other = {name: part(f'{name}_tables_') for name in ('player', 'login', 'data')}
        self.content_sql = self.content.read_text(encoding='utf-8', errors='replace')
        self.columns = {t: [c for c in re.findall(r'^\s+`([^`]+)`', body, re.M)]
                        for t, body in CREATE_RE.findall(self.content_sql)}
        self.other_tables = {name: set(re.findall(r'^CREATE TABLE `([^`]+)`',
                                                  path.read_text(encoding='utf-8', errors='replace'), re.M))
                             for name, path in self.other.items()}
        self.drop_sql = self.drop.read_text(encoding='utf-8', errors='replace')
        self.drops = set(DROP_RE.findall(self.drop_sql))

    @property
    def release_date(self) -> datetime.date | None:
        """The release's date, from its content dump's name (alkabor_2026-11-18.sql), or None."""
        found = RELEASE_DATE_RE.search(self.content.name)
        if not found:
            return None
        try:
            return datetime.date(*(int(part) for part in found.groups()))
        except ValueError:
            return None

    def protected(self) -> set[str]:
        """Every table this release must leave alone: the known player tables and the release's other parts."""
        return PROTECTED_TABLES | set().union(*self.other_tables.values())

    def problems(self) -> list[str]:
        """What would make loading this release touch anything but content tables."""
        found = []
        content = set(self.columns)
        for number, line in enumerate(self.drop_sql.splitlines(), start=1):
            if line.strip() and not DROP_RE.match(line.strip()):
                found.append(f'drop_system.sql line {number} is not a DROP TABLE IF EXISTS: {line.strip()[:80]}')
        touched = self.drops | content
        for table in sorted(touched & PROTECTED_TABLES):
            found.append(f'The release drops or creates {table}, a character or account table.')
        for table in sorted(t for t in touched if PROTECTED_NAME.match(t) and t not in TABLES_WITH_PLAYER_ROWS):
            found.append(f'The release drops or creates {table}, whose name marks it as player data.')
        for name, tables in self.other_tables.items():
            for table in sorted(content & tables):
                found.append(f'The content dump creates {table}, one of the {name} tables.')
            for table in sorted(self.drops & tables):
                found.append(f'drop_system.sql drops {table}, one of the {name} tables.')
        for table in sorted(self.drops - content):
            found.append(f'drop_system.sql drops {table}, which the content dump does not create.')
        inserts = set(re.findall(r'^INSERT INTO `([^`]+)`', self.content_sql, re.M))
        for table in sorted(inserts - content):
            found.append(f'The content dump fills {table}, which it does not create.')
        for number, line in enumerate(self.content_sql.splitlines(), start=1):
            if line and not line.startswith(ALLOWED_STATEMENTS) and not line.lstrip().startswith(('PRIMARY', 'KEY', 'UNIQUE', 'CONSTRAINT', 'FULLTEXT', '`')):
                found.append(f'The content dump has an unexpected statement on line {number}: {line[:80]}')
                break
        return found

    def values(self, table: str, column: str) -> set[str]:
        """Every value of one column in the dump's rows of a table, as written (strings unquoted)."""
        position = self.columns[table].index(column)
        values = set()
        for found_table, body in INSERT_RE.findall(self.content_sql):
            if found_table != table:
                continue
            depth, field, row = 0, 0, []
            for token in TOKEN_RE.findall(body):
                if token == '(':
                    depth, field, row = 1, 0, []
                elif token == ')':
                    depth = 0
                    if len(row) > position:
                        values.add(row[position])
                elif token == ',':
                    if depth:
                        field += 1
                elif depth:
                    value = token.strip()
                    row.append(value[1:-1].replace("\\'", "'").replace("''", "'") if value.startswith("'") else value)
        return values


def file_sha256(path: Path) -> str:
    """The SHA-256 of a file, as sha256sum prints it."""
    digest = hashlib.sha256()
    with open(path, 'rb') as file:
        for block in iter(lambda: file.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def open_release(path: Path) -> tuple[Path, tempfile.TemporaryDirectory | None]:
    """The folder holding the release's .sql files, extracting a .zip first."""
    if path.is_file() and path.suffix == '.zip':
        temp = tempfile.TemporaryDirectory(prefix='takp_release_')
        with zipfile.ZipFile(path) as archive:
            archive.extractall(temp.name)
        root = Path(temp.name)
    elif path.is_dir():
        temp, root = None, path
    else:
        raise CommandError(f'{path} is not a .zip file or a folder.')
    folders = {p.parent for p in root.rglob('drop_system.sql')}
    if len(folders) != 1:
        raise CommandError(f'Expected one release folder (with drop_system.sql) in {path}, found {len(folders)}.')
    return folders.pop(), temp


class Command(BaseCommand):
    help = 'Replace the game database content with a TAKP database release, keeping player and login data.'

    def add_arguments(self, parser):
        parser.add_argument('release', help='alkabor_latest.zip, or the folder extracted from it')
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--check', action='store_true', help='Check the release against this site; change nothing')
        mode.add_argument('--apply', action='store_true', help='Back up the content tables, then load the release')
        parser.add_argument('--backup-dir', default=str(Path(settings.BASE_DIR) / 'takp_backups'),
                            help='Where the backup of the current content tables is written')
        parser.add_argument('--no-input', action='store_true', help='Do not ask to confirm --apply')
        parser.add_argument('--commit', default='',
                            help='The EQMacEmu/Server commit the release comes from, recorded with it')
        parser.add_argument('--source-url', default='', help='Where the release file was downloaded from, recorded '
                                                             'with it')

    def handle(self, *args, **options):
        path = Path(options['release']).expanduser()
        folder, temp = open_release(path)
        options['sha256'] = file_sha256(path) if path.is_file() else ''
        try:
            self.run(Release(folder), options)
        finally:
            if temp:
                temp.cleanup()

    # -- steps ---------------------------------------------------------------------------------------------------

    def run(self, release, options):
        db = settings.DATABASES[GAME_DB]
        self.stdout.write(f"Release: {release.content.name} ({len(release.columns)} content tables)")
        self.stdout.write(f"Game database: {db['NAME']} on {db.get('HOST') or 'localhost'}")

        problems = release.problems()
        live = self.live_tables()
        if 'character_data' not in live or 'account' not in live:
            problems.append(f"{db['NAME']} has no character_data or account table: it doesn't look like a TAKP game "
                            f"database.")
        names = {alias: settings.DATABASES[alias]['NAME'] for alias in settings.DATABASES}
        if list(names.values()).count(db['NAME']) > 1:
            problems.append(f"{db['NAME']} is also this site's {[a for a, n in names.items() if n == db['NAME'] and a != GAME_DB]} "
                            f"database; the game content must be in a database of its own.")
        problems += self.live_player_columns(release, live)
        if problems:
            raise CommandError('Stopped, nothing was changed:\n  ' + '\n  '.join(problems))
        self.stdout.write(self.style.SUCCESS('1. Safety: the release replaces content tables only.'))

        missing = self.schema_gaps(release)
        if missing:
            self.stdout.write(self.style.WARNING('2. Schema: columns the site reads that the release lacks:'))
            for line in missing:
                self.stdout.write(f'     {line}')
        else:
            self.stdout.write(self.style.SUCCESS("2. Schema: the release has every column the site's game models read."))

        self.stdout.write('3. Links: site records whose game ID the release lacks (now -> after loading):')
        self.report_links(lambda table, column: release.values(table, column), compare_live=True)

        if options['check']:
            self.stdout.write('Checked only; nothing was changed. Run with --apply to load the release.')
            return
        if missing:
            raise CommandError('Stopped before changing anything: the site would read columns the release lacks.')
        if not options['no_input']:
            answer = input(f"Replace the {len(release.columns)} content tables of {db['NAME']}? Player, login and "
                           f"data tables are kept. Type 'yes' to continue: ")
            if answer.strip().lower() != 'yes':
                self.stdout.write('Cancelled; nothing was changed.')
                return

        kept = sorted((release.protected() & live) | ({t for t in live if PROTECTED_NAME.match(t)} - set(release.columns)))
        before = self.fingerprints(kept)
        player_rows = self.save_player_rows(live)
        backup = self.backup(sorted(set(release.columns) & live), Path(options['backup_dir']))
        self.stdout.write(self.style.SUCCESS(f'4. Backup: {backup}'))

        self.mysql(release.drop)
        self.mysql(release.content)
        self.stdout.write(self.style.SUCCESS('5. Applied: drop_system.sql, then the content dump.'))

        restored = self.restore_player_rows(player_rows)
        after = self.fingerprints(kept)
        changed = [f'{t}: {before[t]} -> {after[t]}' for t in kept if before[t] != after[t]]
        if changed:
            raise CommandError('Player, account or data tables changed (restore from the backup above):\n  '
                               + '\n  '.join(changed))
        self.stdout.write(self.style.SUCCESS(f'6. Verified: all {len(kept)} player, account and data tables are '
                                             f'unchanged (row count and checksum).'))
        for table, count in restored.items():
            self.stdout.write(f'   Kept {count} character rows of {table} (custom titles the game server made).')
        call_command('check_db_schema', database=GAME_DB, stdout=self.stdout)
        self.stdout.write('   Links after loading:')
        self.report_links(self.live_values)
        recorded = self.record(release, options)
        self.stdout.write(self.style.SUCCESS(f'7. Recorded: {recorded}'))
        cache.clear()
        self.stdout.write(self.style.SUCCESS('   Cache cleared. Done.'))
        self.stdout.write(f"To undo: gunzip -c {backup} | mariadb -u <user> -p {db['NAME']}")

    # -- helpers -------------------------------------------------------------------------------------------------

    def record(self, release, options):
        """Save the loaded release in the site's database (zones.GameDataRelease); returns what was saved."""
        model = apps.get_model('zones', 'GameDataRelease')
        return model.objects.create(
            loaded_at=datetime.datetime.now(datetime.timezone.utc), release_date=release.release_date,
            commit=options.get('commit') or '', sha256=options.get('sha256') or '',
            source_url=options.get('source_url') or '',
            notes=f'Loaded by load_takp_release from {release.content.name}.')

    def live_player_columns(self, release, live) -> list[str]:
        """Tables the release would drop that, in this database, have a column tying rows to characters or accounts."""
        dropped = sorted((release.drops | set(release.columns)) & live)
        if not dropped:
            return []
        with connections[GAME_DB].cursor() as cursor:
            cursor.execute('SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '
                           'DATABASE() AND TABLE_NAME IN (' + ', '.join(['%s'] * len(dropped)) + ')', dropped)
            found = [(t, c) for t, c in cursor.fetchall() if c.lower() in PLAYER_COLUMNS]
        return [f'The release drops {t}, which has a player column ({c}) here.'
                for t, c in found if TABLES_WITH_PLAYER_ROWS.get(t, '').lower() != c.lower()]

    def save_player_rows(self, live) -> dict[str, tuple[list[str], list[tuple]]]:
        """The player rows of content tables the game server also writes to (TABLES_WITH_PLAYER_ROWS)."""
        saved = {}
        with connections[GAME_DB].cursor() as cursor:
            for table, column in TABLES_WITH_PLAYER_ROWS.items():
                if table not in live:
                    continue
                cursor.execute(f'SELECT * FROM `{table}` WHERE `{column}` > 0')
                names = [d[0] for d in cursor.description]
                saved[table] = (names, cursor.fetchall())
        return saved

    def restore_player_rows(self, saved) -> dict[str, int]:
        """Put the saved player rows back, with their own ids unless the release now uses an id (then a new one)."""
        restored = {}
        with connections[GAME_DB].cursor() as cursor:
            for table, (names, rows) in saved.items():
                cursor.execute(f'SELECT id FROM `{table}`')
                taken = {r[0] for r in cursor.fetchall()}
                for row in rows:
                    values = dict(zip(names, row))
                    if values.get('id') in taken:
                        values.pop('id')
                    cols = ', '.join(f'`{c}`' for c in values)
                    cursor.execute(f'INSERT INTO `{table}` ({cols}) VALUES ({", ".join(["%s"] * len(values))})',
                                   list(values.values()))
                if rows:
                    restored[table] = len(rows)
        return restored

    def fingerprints(self, tables) -> dict[str, tuple[int, int]]:
        """Each table's row count and CHECKSUM TABLE value."""
        found = {}
        with connections[GAME_DB].cursor() as cursor:
            for table in tables:
                cursor.execute(f'SELECT COUNT(*) FROM `{table}`')
                count = cursor.fetchone()[0]
                cursor.execute(f'CHECKSUM TABLE `{table}`')
                found[table] = (count, cursor.fetchone()[1])
        return found

    def live_tables(self) -> set[str]:
        with connections[GAME_DB].cursor() as cursor:
            cursor.execute('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE()')
            return {row[0] for row in cursor.fetchall()}

    def live_values(self, table, column) -> set[str]:
        with connections[GAME_DB].cursor() as cursor:
            cursor.execute(f'SELECT DISTINCT `{column}` FROM `{table}`')
            return {str(row[0]) for row in cursor.fetchall()}

    def schema_gaps(self, release) -> list[str]:
        gaps = []
        for model in apps.get_models():
            if router.db_for_read(model) != GAME_DB or model._meta.db_table not in release.columns:
                continue
            have = {c.lower() for c in release.columns[model._meta.db_table]}
            for field in model._meta.concrete_fields:
                if field.column.lower() not in have:
                    gaps.append(f'{model._meta.label}.{field.name} ({model._meta.db_table}.{field.column})')
        return gaps

    def report_links(self, values_of, compare_live=False):
        cached = {}
        for label, model_path, field, table, column in SITE_LINKS:
            try:
                model = apps.get_model(model_path)
            except LookupError:
                continue
            ids = {str(v) for v in model.objects.exclude(**{f'{field}__isnull': True})
                   .values_list(field, flat=True).distinct() if v not in ('', None)}
            if not ids:
                continue
            for source in (('live', self.live_values),) if compare_live else ():
                key = (source[0], table, column)
                cached.setdefault(key, source[1](table, column))
            key = ('new', table, column)
            cached.setdefault(key, values_of(table, column))
            lost_after = sorted(ids - cached[key])
            if compare_live:
                lost_now = ids - cached[('live', table, column)]
                line = f'     {label}: {len(lost_now)} -> {len(lost_after)} of {len(ids)}'
            else:
                line = f'     {label}: {len(lost_after)} of {len(ids)}'
            if lost_after:
                line += f"  (e.g. {', '.join(lost_after[:8])})"
            self.stdout.write(line)

    def client(self, names) -> tuple[list[str], dict]:
        db = settings.DATABASES[GAME_DB]
        program = next((shutil.which(n) for n in names if shutil.which(n)), None)
        if program is None:
            raise CommandError(f"Neither {' nor '.join(names)} was found.")
        args = [program, '-h', db.get('HOST') or 'localhost', '-P', str(db.get('PORT') or 3306), '-u', db['USER']]
        return args, {**os.environ, 'MYSQL_PWD': db.get('PASSWORD') or ''}

    def backup(self, tables, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        db = settings.DATABASES[GAME_DB]
        path = folder / f"{db['NAME']}_content_{datetime.datetime.now():%Y-%m-%d_%H%M%S}.sql.gz"
        args, env = self.client(('mariadb-dump', 'mysqldump'))
        with gzip.open(path, 'wb') as out:
            dump = subprocess.run([*args, '--single-transaction', '--skip-lock-tables', db['NAME'], *tables],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            if dump.returncode != 0:
                raise CommandError(f'The backup failed, nothing was changed: {dump.stderr.decode()[:500]}')
            out.write(dump.stdout)
        if path.stat().st_size < 1000:
            raise CommandError(f'The backup {path} is nearly empty; stopped before changing anything.')
        return path

    def mysql(self, sql_file: Path):
        db = settings.DATABASES[GAME_DB]
        args, env = self.client(('mariadb', 'mysql'))
        with open(sql_file, 'rb') as source:
            result = subprocess.run([*args, db['NAME']], stdin=source, stderr=subprocess.PIPE, env=env)
        if result.returncode != 0:
            raise CommandError(f'Loading {sql_file.name} failed (restore from the backup): '
                               f'{result.stderr.decode()[:500]}')
