"""The zone tables in common.constants (TAKP's zone table) and the zone filters that read them."""
from django.test import SimpleTestCase

from common.constants import ZONE_ID_TO_SHORT, ZONE_SHORT_TO_LONG
from common.templatetags.zone_filters import zone_filter, zone_short_to_long


class ZoneTableTests(SimpleTestCase):
    def test_every_id_has_a_name(self):
        self.assertEqual([short for short in ZONE_ID_TO_SHORT.values() if short not in ZONE_SHORT_TO_LONG], [])

    def test_ids_are_unique_per_short_name(self):
        shorts = list(ZONE_ID_TO_SHORT.values())
        self.assertEqual(len(shorts), len(set(shorts)))

    def test_names_follow_takp(self):
        # Corrected from the old tables: TAKP's zone.long_name
        self.assertEqual(ZONE_SHORT_TO_LONG['droga'], 'Mines of Droga')
        self.assertEqual(ZONE_SHORT_TO_LONG['feerrott'], 'The Feerrott')
        self.assertEqual(ZONE_SHORT_TO_LONG['velketor'], "Velketor's Labyrinth")
        self.assertEqual(ZONE_SHORT_TO_LONG['kael'], 'Kael Drakkel')

    def test_zone_filter(self):
        self.assertEqual(zone_filter(47, 'long'), 'The Feerrott')
        self.assertEqual(zone_filter(47, 'short'), 'feerrott')
        self.assertEqual(zone_filter(156, 'short'), 'paludal')
        self.assertEqual(zone_filter(66, 'short'), 'gukbottom')
        self.assertEqual(zone_filter(9999, 'long'), 'Unknown')
        self.assertEqual(zone_short_to_long('potimeb'), 'Plane of Time')
