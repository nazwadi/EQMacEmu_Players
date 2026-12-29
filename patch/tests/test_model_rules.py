"""PatchMessage keeps its year in step with its date, and search reads the message as written."""
import datetime
import importlib
from unittest import mock

from django.db import models
from django.test import SimpleTestCase

from patch import search
from patch.models import PatchMessage

UTC = datetime.timezone.utc
migration = importlib.import_module('patch.migrations.0043_year_from_date_unique_date_number_fulltext')


class YearTests(SimpleTestCase):
    def save(self, message, **kwargs):
        with mock.patch.object(models.Model, 'save') as saved:
            message.save(**kwargs)
        return saved.call_args

    def test_the_year_comes_from_the_date(self):
        message = PatchMessage(patch_date=datetime.datetime(2004, 3, 9, tzinfo=UTC))
        self.save(message)
        self.assertEqual(message.patch_year, 2004)

    def test_the_year_is_read_in_utc(self):
        # midnight UTC on January 1 is still December 31 in the Americas
        message = PatchMessage(patch_date=datetime.datetime(2001, 1, 1, tzinfo=UTC))
        self.save(message)
        self.assertEqual(message.patch_year, 2001)

    def test_saving_the_date_alone_saves_the_year_too(self):
        message = PatchMessage(patch_date=datetime.datetime(2010, 5, 1, tzinfo=UTC))
        call = self.save(message, update_fields=['patch_date'])
        self.assertEqual(set(call.kwargs['update_fields']), {'patch_date', 'patch_year'})

    def test_the_year_cannot_be_typed_in(self):
        self.assertFalse(PatchMessage._meta.get_field('patch_year').editable)


class UniqueTests(SimpleTestCase):
    def test_date_and_number_are_unique_together(self):
        constraint = next(c for c in PatchMessage._meta.constraints if c.name == 'patch_unique_date_number')
        self.assertEqual(tuple(constraint.fields), ('patch_date', 'patch_number_this_date'))

    def test_the_migration_names_messages_to_renumber(self):
        rows = [{'patch_date': datetime.datetime(2002, 7, 4, tzinfo=UTC), 'patch_number_this_date': 2, 'n': 2}]
        qs = mock.Mock()
        qs.values.return_value.annotate.return_value.filter.return_value = rows
        apps = mock.Mock()
        apps.get_model.return_value.objects = qs
        with self.assertRaisesMessage(RuntimeError, '2002-07-04 00:00 #2'):
            migration.check_unique(apps, None)


class SearchColumnTests(SimpleTestCase):
    def test_search_matches_title_and_text_as_written(self):
        self.assertEqual(search.FULLTEXT_COLUMNS.split(', '), ['title', 'body_plaintext'])
        where, _ = search.parse_query('lich').sql()
        self.assertIn('MATCH(title, body_plaintext)', where)
