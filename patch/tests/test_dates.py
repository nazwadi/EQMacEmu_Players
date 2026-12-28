from datetime import datetime, timedelta, timezone

from django.template import Context, Template
from django.test import SimpleTestCase, override_settings

from patch.templatetags.patch_dates import as_written


@override_settings(TIME_ZONE='America/New_York')
class AsWrittenTests(SimpleTestCase):
    """Patch dates are stored as written; the site's time zone must not move them to the day before."""
    template = Template('{% load patch_dates %}{{ when|as_written|date:"M j, Y H:i" }}')

    def test_midnight_message_keeps_its_day(self):
        when = datetime(2020, 12, 8, tzinfo=timezone.utc)
        self.assertEqual(self.template.render(Context({'when': when})), 'Dec 8, 2020 00:00')

    def test_time_as_written(self):
        when = datetime(1999, 4, 12, 19, 0, tzinfo=timezone.utc)
        self.assertEqual(self.template.render(Context({'when': when})), 'Apr 12, 1999 19:00')

    def test_aware_value_in_another_zone(self):
        when = datetime(2020, 12, 8, 1, 0, tzinfo=timezone(timedelta(hours=1)))
        self.assertEqual(as_written(when), datetime(2020, 12, 8, 0, 0))

    def test_naive_value_from_raw_sql_is_unchanged(self):
        when = datetime(1998, 7, 7, 16, 18)
        self.assertIs(as_written(when), when)
