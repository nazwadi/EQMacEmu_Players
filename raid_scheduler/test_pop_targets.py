"""The Planes of Power raid targets that migration 0005 adds."""
import importlib
import re

from django.test import SimpleTestCase

from common.constants import ZONE_SHORT_TO_LONG

seed = importlib.import_module('raid_scheduler.migrations.0005_planes_of_power_raid_targets')


class PopTargetTests(SimpleTestCase):
    def test_names_are_unique(self):
        names = [name for name, _ in seed.TARGETS]
        self.assertEqual(len(names), len(set(names)))

    def test_zones_are_takp_zone_names(self):
        for _, zone in seed.TARGETS:
            match = re.fullmatch(r'(.+) \((\w+)\)', zone)
            if match:  # a name two zones share, with the short name
                self.assertEqual(ZONE_SHORT_TO_LONG[match.group(2)], match.group(1), zone)
            else:
                self.assertIn(zone, ZONE_SHORT_TO_LONG.values(), zone)

    def test_six_tribunal_trials(self):
        # pojustice/The_Tribunal.lua
        trials = sorted(name for name, zone in seed.TARGETS if zone == 'Plane of Justice')
        self.assertEqual(trials, ['Trial of Execution', 'Trial of Flame', 'Trial of Hanging', 'Trial of Lashing',
                                  'Trial of Stoning', 'Trial of Torture'])

    def test_descriptions_group_under_pop(self):
        self.assertEqual(seed.description('Plane of Fire'), 'PoP — Plane of Fire')
