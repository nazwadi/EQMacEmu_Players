"""Migration 0032: Baldio's fuller October 3, 2000 message, added as another version."""
import importlib

from django.test import SimpleTestCase

from patch.models import PatchSource
from patch.tagging import current_topic_slug
from patch.tests.test_tagging import TOPICS_BEFORE_0086, tags_before_0086
from patch.utils import date_slug, title_from_header

copies = importlib.import_module('patch.migrations.0030_list_other_copies')
october = importlib.import_module('patch.migrations.0032_fuller_october_3_2000_version')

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
        self.assertEqual(sorted(tags), sorted(tags_before_0086(text)))  # the rules when the migration ran
        self.assertTrue(set(tags) <= set(TOPICS_BEFORE_0086))
        for name, url, language, posted, note in module.SOURCES:
            self.assertTrue(name and url.startswith('http'))
            for field, value in (('name', name), ('url', url), ('posted', posted), ('note', note)):
                self.assertLessEqual(len(value), LIMITS[field])

    def test_october_3_2000(self):
        self.check_message(october, october.OCT3)
        self.assertEqual(october.FIRST[1], copies.COPIES[october.FIRST[0]][0])
        self.assertIn(october.BALDIO_NOTE_BY_0030, [r[4] for r in copies.COPIES[october.FIRST[0]][1]])
