"""Migration 0030: the other known copies of each message's text."""
import importlib

from django.test import SimpleTestCase

eqtrade = importlib.import_module('patch.migrations.0027_eqtrade_and_wiki_sources')
redate = importlib.import_module('patch.migrations.0028_redate_smedley_update_and_note_april_1999_dates')
copies = importlib.import_module('patch.migrations.0030_list_other_copies')


class CopiesTests(SimpleTestCase):
    """0030's copies must be well formed and tied to the same text as the earlier migrations."""

    def test_same_fingerprint_rule(self):
        for text in ('', 'A b, C!', 'Patch message\r\n- The EverQuest Team'):
            self.assertEqual(copies.fingerprint(text), redate.fingerprint(text))

    def test_copies_are_well_formed(self):
        from patch.models import PatchSource
        limits = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}
        for slug, (fp, rows) in copies.COPIES.items():
            self.assertRegex(slug, r'^\d{4}-\d\d-\d\d-\d+$')
            self.assertRegex(fp, r'^[0-9a-f]{12}$')
            self.assertEqual(len({(name, url) for name, url, *_ in rows}), len(rows), slug)
            for name, url, language, posted, note in rows:
                self.assertTrue(name and url.startswith('http'), slug)
                self.assertLessEqual(len(name), limits['name'])
                self.assertLessEqual(len(url), limits['url'])
                self.assertLessEqual(len(note), limits['note'])
                self.assertLessEqual(len(posted), limits['posted'])
                self.assertIn(language, ('', 'Japanese'))
                if posted:
                    self.assertRegex(posted, r'^[A-Z][a-z]+ \d{1,2}, 1999 at \d\d:\d\d CST$')

    def test_credited_posting_times(self):
        for slug, (fp, url, posted) in copies.CREDITED_POSTED.items():
            self.assertIn('eqtrade.com/cgi/news.pl?id=', url)
            self.assertRegex(posted, r'^[A-Z][a-z]+ \d{1,2}, 1999 at \d\d:\d\d CST$')

    def test_fingerprints_agree_with_earlier_migrations(self):
        known = {slug: v[0] for slug, v in eqtrade.SOURCES.items()}
        known[redate.AFTER[0]] = redate.SMEDLEY_FP
        for slug, (fp, rows) in copies.COPIES.items():
            if slug in known and slug != redate.BEFORE[0]:
                self.assertEqual(fp, known[slug], slug)
