"""Migration 0031: eqtrade.com credited for two 1999 messages."""
import importlib

from django.test import SimpleTestCase

from patch.models import PatchSource

copies = importlib.import_module('patch.migrations.0030_list_other_copies')
credit = importlib.import_module('patch.migrations.0031_credit_eqtrade_for_two_1999_messages')

LIMITS = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}


class CreditTests(SimpleTestCase):
    def test_swaps_start_from_0030(self):
        for slug, (fp, url, eqtrade_note, zam_note) in credit.SWAPS.items():
            data_fp, rows = copies.COPIES[slug]
            self.assertEqual(fp, data_fp, slug)
            self.assertIn(('eqtrade.com', url), [(r[0], r[1]) for r in rows], slug)
            self.assertLessEqual(len(eqtrade_note), LIMITS['note'])
            self.assertLessEqual(len(zam_note), LIMITS['note'])
