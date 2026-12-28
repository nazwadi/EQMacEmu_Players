"""Migration 0022 (sources, other dates, known missing messages) and the source rule the importer shares with it."""
import datetime
import hashlib
import importlib

from django.test import SimpleTestCase

from patch.management.commands.import_patches import text_key
from patch.utils import URL_SOURCES, source_name_for

migration = importlib.import_module('patch.migrations.0022_record_sources_and_other_dates')


class SourceNameTests(SimpleTestCase):
    def test_known_sites(self):
        self.assertEqual(source_name_for('https://forums.daybreakgames.com/eq/index.php?threads/x.1/'),
                         'Daybreak Games forums')
        self.assertEqual(source_name_for('http://everquest.allakhazam.com/history/patches-2002-1.html'), 'Allakhazam')

    def test_other_sites_are_named_by_host(self):
        self.assertEqual(source_name_for('https://www.example.com/news/1'), 'example.com')
        self.assertEqual(source_name_for('https://notallakhazam.com/x'), 'notallakhazam.com')

    def test_no_url(self):
        self.assertEqual(source_name_for(None), '')
        self.assertEqual(source_name_for(''), '')

    def test_migration_uses_the_same_sites(self):
        self.assertEqual(migration.URL_SOURCES, URL_SOURCES)


class FingerprintTests(SimpleTestCase):
    def test_same_as_the_importers_text_key(self):
        text = "Hello All,\r\n\r\nThe servers will be down tonight—at Midnight PDT.\x92"
        self.assertEqual(migration.fingerprint(text), hashlib.sha1(text_key(text).encode()).hexdigest()[:12])

    def test_ignores_line_wrapping_and_punctuation(self):
        self.assertEqual(migration.fingerprint('A patch,\r\nnow.'), migration.fingerprint('a patch now'))


class RecordedDataTests(SimpleTestCase):
    def test_sources(self):
        for slug, (fp, name, url) in migration.SOURCES.items():
            self.assertRegex(slug, r'^\d{4}-\d{2}-\d{2}-\d+$')
            self.assertRegex(fp, r'^[0-9a-f]{12}$')
            self.assertTrue(name)
            self.assertRegex(url, r'^https?://')

    def test_other_dates(self):
        for slug, fp, day, name, url, note in migration.DATE_CLAIMS:
            claimed = datetime.date.fromisoformat(day)
            self.assertNotEqual(claimed, datetime.date.fromisoformat(slug[:10]), slug)
            self.assertTrue(name and note)

    def test_live_messages_have_their_posting_day_recorded(self):
        claimed = {slug for slug, *_ in migration.DATE_CLAIMS}
        self.assertLessEqual({slug for slug, _ in migration.LIVE}, claimed)

    def test_known_missing(self):
        self.assertEqual(len(migration.KNOWN_MISSING), 12)
        for day, description, name, url, language, note in migration.KNOWN_MISSING:
            datetime.date.fromisoformat(day)
            self.assertTrue(description and name)
