"""Migration 0035: the TAKP wiki listed as another copy."""
import importlib

from django.test import SimpleTestCase

from patch.models import PatchSource

m = importlib.import_module('patch.migrations.0035_list_takp_wiki_copies')
LIMITS = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}


class TakpWikiCopyTests(SimpleTestCase):
    def test_fields_fit(self):
        self.assertLessEqual(len(m.NAME), LIMITS['name'])
        self.assertLessEqual(len(m.URL), LIMITS['url'])
        for slug, (fp, note) in m.COPIES.items():
            self.assertRegex(fp, r'^[0-9a-f]{12}$', slug)
            self.assertLessEqual(len(note), LIMITS['note'], slug)

    def test_live_messages_only(self):
        """The page's Live section runs April 1999 to February 2007."""
        for slug in m.COPIES:
            self.assertGreaterEqual(slug, '1999-04-06')
            self.assertLess(slug, '2007-02-14')

    def test_one_partial_copy(self):
        self.assertEqual([s for s, (fp, note) in m.COPIES.items() if note], ['1999-04-28-2'])

    def test_fingerprint_matches_0030(self):
        copies = importlib.import_module('patch.migrations.0030_list_other_copies')
        self.assertEqual(m.fingerprint('Hello, World!'), copies.fingerprint('Hello, World!'))
