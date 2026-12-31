"""Migration 0033: the July 16, 1999 Test Server patch message, added from EQVault's copy."""
import importlib

from django.test import SimpleTestCase

from patch.models import PatchSource
from patch.tagging import PATCH_TAGS, current_topic_slug, tag_slugs_for
from patch.utils import date_slug, title_from_header


july = importlib.import_module('patch.migrations.0033_add_july_16_1999_test_server_patch')

LIMITS = {f.name: f.max_length for f in PatchSource._meta.fields if getattr(f, 'max_length', None)}


class AddedMessageTests(SimpleTestCase):
    def check_message(self, module, text):
        fields = module.FIELDS
        day = fields['patch_date'].date()
        self.assertEqual(fields['slug'], date_slug(day, fields['patch_number_this_date']))
        self.assertEqual(fields['title'], title_from_header(fields['header'], day))
        self.assertEqual(fields['patch_year'], day.year)
        self.assertEqual(fields['body_plaintext'], text)
        tags = [current_topic_slug(t) for t in module.TAGS]  # stored with the slugs before 0079
        self.assertEqual(sorted(tags), sorted(tag_slugs_for(text)))
        self.assertTrue(set(tags) <= {slug for slug, _ in PATCH_TAGS})
        for name, url, language, posted, note in module.SOURCES:
            self.assertTrue(name and url.startswith('http'))
            for field, value in (('name', name), ('url', url), ('posted', posted), ('note', note)):
                self.assertLessEqual(len(value), LIMITS[field])

    def test_july_16_1999(self):
        self.check_message(july, july.JUL16)
        self.assertEqual(july.MISSING['date'], july.FIELDS['patch_date'].date())
