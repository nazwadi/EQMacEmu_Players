"""Migrations 0022, 0024 and 0027 to 0029 (sources, other dates, known missing messages) and the source rule the importer shares."""
import datetime
import hashlib
import importlib

from django.test import SimpleTestCase

from patch.management.commands.import_patches import text_key
from patch.utils import URL_SOURCES, source_name_for

migration = importlib.import_module('patch.migrations.0022_record_sources_and_other_dates')
correction = importlib.import_module('patch.migrations.0024_correct_sources_and_list_all_missing_messages')
eqtrade = importlib.import_module('patch.migrations.0027_eqtrade_and_wiki_sources')
redate = importlib.import_module('patch.migrations.0028_redate_smedley_update_and_note_april_1999_dates')
source_list = importlib.import_module('patch.migrations.0029_move_sources_into_a_list')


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


class EqtradeSourceTests(SimpleTestCase):
    """0027 must recognise messages by the same fingerprints as 0022 and 0024, and change only what it names."""

    def test_same_fingerprint_rule(self):
        self.assertEqual(eqtrade.fingerprint('Hello, World!'), migration.fingerprint('Hello, World!'))

    def test_fingerprints_agree_with_earlier_migrations(self):
        seen = {slug: fp for slug, (fp, *_) in migration.SOURCES.items()}
        seen.update({slug: fp for slug, (fp, *_) in correction.SOURCES.items()})
        for slug, (fp, before, after) in eqtrade.SOURCES.items():
            if slug in seen:
                self.assertEqual(seen[slug], fp, slug)

    def test_sources_change_and_are_well_formed(self):
        for slug, (fp, before, after) in eqtrade.SOURCES.items():
            datetime.date.fromisoformat(slug[:10])
            self.assertRegex(fp, r'^[0-9a-f]{12}$')
            self.assertNotEqual(before[:2], after[:2], slug)
            self.assertTrue(after[0], slug)
            self.assertRegex(after[1], r'^https?://')
            if after[0] == eqtrade.EQTRADE:
                self.assertRegex(after[1], r'^http://web\.archive\.org/web/\d{14}/http://www\.eqtrade\.com/cgi/news\.pl\?id=\d+$')

    def test_notes_are_new_or_cleared(self):
        for slug, (fp, before, after) in eqtrade.SOURCES.items():
            self.assertIn(before[2], ('', eqtrade.OLD_IMPORT, eqtrade.REDATED_NOTE), slug)
            self.assertNotIn(eqtrade.OLD_IMPORT, after[2], slug)

    def test_date_claims(self):
        for slug, (day, name, url, note) in eqtrade.DATE_CLAIMS.items():
            self.assertNotEqual(day, datetime.date.fromisoformat(slug[:10]), slug)
            self.assertIn(slug, eqtrade.SOURCES)
            self.assertTrue(name and note)
            self.assertLessEqual(len(note), 255)

    def test_known_missing(self):
        listed = {(datetime.date.fromisoformat(d), x) for d, x, *_ in correction.KNOWN_MISSING if d}
        for key, (before, after) in eqtrade.KNOWN_MISSING.items():
            self.assertIn(key, listed)
            self.assertNotEqual(before[:2], after[:2])
            self.assertRegex(after[1], r'^https?://')


class SmedleyRedateTests(SimpleTestCase):
    """0028 must pick up exactly what 0027 left, and follow the site's address and title rules."""

    def test_starts_from_0027(self):
        fp, before, after = eqtrade.SOURCES[redate.BEFORE[0]]
        self.assertEqual(redate.SMEDLEY_FP, fp)
        self.assertEqual(redate.NOTES_BY_0027, after[2])
        claim = eqtrade.DATE_CLAIMS[redate.BEFORE[0]]
        self.assertEqual(redate.EQTRADE_CLAIM_BY_0027, claim)
        self.assertEqual(redate.CITIZENS[1], eqtrade.SOURCES[redate.CITIZENS[0]][0])

    def test_address_and_title(self):
        from patch.utils import date_slug, title_from_header
        for slug, title, when, number in (redate.BEFORE, redate.AFTER):
            self.assertEqual(slug, date_slug(when.date(), number))
        self.assertEqual(redate.AFTER[1], title_from_header('April 27, 1999', redate.AFTER[2].date()) + ' (2)')

    def test_dates_given_elsewhere_differ_from_the_new_date(self):
        new_day = redate.AFTER[2].date()
        claims = [redate.PATCHEQ_CLAIM_BEFORE, *redate.NEW_CLAIMS]
        for day, source, url, note in claims:
            self.assertNotEqual(day, new_day, source)
        self.assertNotEqual(redate.CITIZENS_CLAIM[0], datetime.date.fromisoformat(redate.CITIZENS[0][:10]))
        for day, source, url, note in claims + [redate.CITIZENS_CLAIM]:
            self.assertLessEqual(len(note), 255)
        self.assertLessEqual(len(redate.PATCHEQ_CLAIM_NOTE), 255)

    def test_notes_explain_the_disagreement(self):
        for date in ('April 27', 'April 28', 'April 29'):
            self.assertIn(date, redate.NOTES)


class SourceListTests(SimpleTestCase):
    """0029 must copy each source into the list before the old fields go."""

    def test_sources_are_copied_before_the_old_fields_are_removed(self):
        from django.db import migrations
        kinds = [type(op) for op in source_list.Migration.operations]
        self.assertEqual(kinds, [migrations.CreateModel, migrations.RunPython] + [migrations.RemoveField] * 3)
        self.assertIsNotNone(source_list.Migration.operations[1].reverse_code)
