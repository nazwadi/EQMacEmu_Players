"""The release checks of manage.py load_takp_release, on a tiny made-up release (no database needed)."""
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from common.management.commands.load_takp_release import Release

CONTENT = """/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `items` (
  `id` int(11) NOT NULL DEFAULT 0,
  `Name` varchar(64) NOT NULL DEFAULT '',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;
INSERT INTO `items` VALUES (1001,'Cloth Cap'),(1002,'It''s (a) cap, really'),(1003,'Back\\\\slash');
CREATE TABLE `zone` (
  `short_name` varchar(32) DEFAULT NULL,
  `zoneidnumber` int(4) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=latin1;
INSERT INTO `zone` VALUES ('qeynos',1),('befallen',36);
"""


class ReleaseTests(SimpleTestCase):
    def release(self, content=CONTENT, drop='DROP TABLE IF EXISTS items;\nDROP TABLE IF EXISTS zone;\n'):
        folder = Path(tempfile.mkdtemp())
        (folder / 'alkabor_2026-01-01.sql').write_text(content)
        (folder / 'drop_system.sql').write_text(drop)
        (folder / 'player_tables_2026-01-01.sql').write_text('CREATE TABLE `character_data` (\n  `id` int\n);\n')
        (folder / 'login_tables_2026-01-01.sql').write_text('CREATE TABLE `tblLoginServerAccounts` (\n  `id` int\n);\n')
        (folder / 'data_tables_2026-01-01.sql').write_text('CREATE TABLE `rule_values` (\n  `id` int\n);\n')
        return Release(folder)

    def test_a_clean_release_passes(self):
        release = self.release()
        self.assertEqual(release.problems(), [])
        self.assertEqual(release.columns['items'], ['id', 'Name'])

    def test_values_read_quoted_strings(self):
        release = self.release()
        self.assertEqual(release.values('items', 'id'), {'1001', '1002', '1003'})
        self.assertIn("It's (a) cap, really", release.values('items', 'Name'))
        self.assertEqual(release.values('zone', 'short_name'), {'qeynos', 'befallen'})

    def test_dropping_a_player_table_is_stopped(self):
        problems = self.release(drop='DROP TABLE IF EXISTS items;\nDROP TABLE IF EXISTS character_data;\n').problems()
        self.assertTrue(any('character_data, one of the player tables' in p for p in problems))

    def test_creating_a_login_table_is_stopped(self):
        content = CONTENT + 'CREATE TABLE `tblLoginServerAccounts` (\n  `id` int\n);\n'
        self.assertTrue(any('login tables' in p for p in self.release(content=content).problems()))

    def test_other_statements_are_stopped(self):
        for statement in ('DELETE FROM account;', 'UPDATE character_data SET id=1;', 'DROP TABLE account;',
                          'USE takp_ls;', 'TRUNCATE character_data;'):
            problems = self.release(content=CONTENT + statement + '\n').problems()
            self.assertTrue(any('unexpected statement' in p for p in problems), statement)

    def test_known_character_tables_are_stopped_even_if_the_release_omits_them(self):
        # character_buffs isn't in this made-up release's player part; the server's own list still protects it
        problems = self.release(drop='DROP TABLE IF EXISTS items;\nDROP TABLE IF EXISTS character_buffs;\n').problems()
        self.assertTrue(any('character_buffs, a character or account table' in p for p in problems))

    def test_account_and_login_tables_are_stopped(self):
        for table in ('account', 'account_ip', 'login_accounts', 'tblWorldServerRegistration', 'petitions'):
            problems = self.release(drop=f'DROP TABLE IF EXISTS items;\nDROP TABLE IF EXISTS {table};\n').problems()
            self.assertTrue(any(f'{table}, a character or account table' in p for p in problems), table)

    def test_player_looking_names_are_stopped(self):
        for table in ('qs_player_speech', 'character_new_thing', 'guild_bank', 'player_event_logs', 'webdata_x'):
            content = CONTENT + f'CREATE TABLE `{table}` (\n  `id` int\n);\n'
            problems = self.release(content=content).problems()
            self.assertTrue(any(f'{table}, whose name marks it as player data' in p for p in problems), table)

    def test_character_creation_rules_and_titles_are_content(self):
        content = CONTENT + ('CREATE TABLE `char_create_combinations` (\n  `id` int\n);\n'
                             'CREATE TABLE `titles` (\n  `id` int,\n  `char_id` int\n);\n')
        drop = ('DROP TABLE IF EXISTS items;\nDROP TABLE IF EXISTS zone;\n'
                'DROP TABLE IF EXISTS char_create_combinations;\nDROP TABLE IF EXISTS titles;\n')
        self.assertEqual(self.release(content=content, drop=drop).problems(), [])

    def test_drop_system_may_only_drop_tables(self):
        for line in ('DELETE FROM account;', 'DROP DATABASE takp_gamedb;', 'TRUNCATE character_data;'):
            problems = self.release(drop=f'DROP TABLE IF EXISTS items;\n{line}\n').problems()
            self.assertTrue(any('is not a DROP TABLE IF EXISTS' in p for p in problems), line)

    def test_live_player_columns_stop_the_load(self):
        from unittest import mock
        from common.management.commands.load_takp_release import Command
        cursor = mock.MagicMock()
        cursor.fetchall.return_value = [('items', 'id'), ('items', 'charid'), ('titles', 'char_id'), ('zone', 'owner')]
        connection = mock.MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        with mock.patch('common.management.commands.load_takp_release.connections', {'game_database': connection}):
            problems = Command().live_player_columns(self.release(), {'items', 'zone', 'titles'})
        self.assertEqual(problems, ['The release drops items, which has a player column (charid) here.'])
