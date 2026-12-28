"""Migrations 0022 and 0024 (sources, other dates, known missing messages) and the source rule the importer shares."""
import datetime
import hashlib
import importlib

from django.test import SimpleTestCase

from patch.management.commands.import_patches import text_key
from patch.utils import URL_SOURCES, source_name_for

migration = importlib.import_module('patch.migrations.0022_record_sources_and_other_dates')
correction = importlib.import_module('patch.migrations.0024_correct_sources_and_list_all_missing_messages')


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


class CorrectionTests(SimpleTestCase):
    """0024 must agree with 0022 on fingerprints, and recognise exactly what 0022 set."""

    def test_same_fingerprint_rule(self):
        self.assertEqual(correction.fingerprint('A patch,\r\nnow.'), migration.fingerprint('A patch,\r\nnow.'))

    def test_sources(self):
        for slug, (fp, name, url, language) in correction.SOURCES.items():
            self.assertRegex(slug, r'^\d{4}-\d{2}-\d{2}-\d+$')
            self.assertRegex(fp, r'^[0-9a-f]{12}$')
            self.assertTrue(name)
            self.assertRegex(url, r'^https?://')
            self.assertIn(language, ('', 'Japanese', 'Chinese'))

    def test_what_0022_set_is_recorded_exactly(self):
        for slug, (name, url) in correction.SET_BY_0022.items():
            self.assertEqual(migration.SOURCES[slug][1:], (name, url), slug)
        for key, note in correction.NOTES_BY_0022.items():
            self.assertIn((*key, note), [(s, d, n, t) for s, _, d, n, _, t in migration.DATE_CLAIMS])
        old = {(d, x, n) for d, x, n, *_ in migration.KNOWN_MISSING}
        self.assertEqual(set(correction.KNOWN_MISSING_BY_0022), old)

    def test_one_fingerprint_per_message(self):
        seen = {slug: fp for slug, (fp, *_) in migration.SOURCES.items()}
        for slug, (fp, *_) in correction.SOURCES.items():
            self.assertEqual(seen.setdefault(slug, fp), fp, slug)
        for slug, fp, *_ in correction.DATE_CLAIMS:
            self.assertEqual(seen.setdefault(slug, fp), fp, slug)
        for slug, fp in correction.LIVE + correction.POSTED:
            self.assertEqual(seen.setdefault(slug, fp), fp, slug)

    def test_other_dates(self):
        for slug, fp, day, name, url, note in correction.DATE_CLAIMS:
            self.assertNotEqual(datetime.date.fromisoformat(day), datetime.date.fromisoformat(slug[:10]), slug)
            self.assertTrue(name and note)

    def test_a_message_has_one_date_basis(self):
        self.assertFalse({s for s, _ in correction.LIVE} & {s for s, _ in correction.POSTED})

    def test_known_missing(self):
        undated = 0
        for day, description, name, url, language, note in correction.KNOWN_MISSING:
            if day is None:
                undated += 1
                self.assertIn('Undated', note)
            else:
                datetime.date.fromisoformat(day)
            self.assertTrue(description and name)
            self.assertRegex(url, r'^https?://')
            self.assertIn(language, ('', 'Japanese', 'Chinese'))
        self.assertEqual(undated, 2)
