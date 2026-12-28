import datetime
from types import SimpleNamespace

from django.test import SimpleTestCase, override_settings

from patch.citation import citations


def message(title='1999 04 29 2', slug='1999-04-29-2', day=datetime.datetime(1999, 4, 29, 19, 30, tzinfo=datetime.timezone.utc)):
    return SimpleNamespace(title=title, slug=slug, patch_date=day,
                           get_absolute_url=lambda: f'/patch/view/{slug}')


@override_settings(SITE_URL='https://www.example.com/', SITE_NAME='Example Archive')
class CitationTests(SimpleTestCase):
    accessed = datetime.date(2026, 12, 28)

    def test_chicago(self):
        self.assertEqual(
            citations(message(), self.accessed)['chicago'],
            '“1999 04 29 2.” Example Archive. April 29, 1999. Accessed December 28, 2026. '
            'https://www.example.com/patch/view/1999-04-29-2.')

    def test_bibtex(self):
        self.assertEqual(citations(message(), self.accessed)['bibtex'], '\n'.join([
            '@misc{everquest-patch-1999-04-29-2,',
            '  title        = {{1999 04 29 2}},',
            '  howpublished = {Example Archive},',
            '  year         = {1999},',
            '  month        = apr,',
            '  url          = {https://www.example.com/patch/view/1999-04-29-2},',
            '  urldate      = {2026-12-28},',
            '  note         = {Patch message dated April 29, 1999},',
            '}',
        ]))

    def test_day_as_written_not_local_time(self):
        early = message(day=datetime.datetime(2000, 1, 20, 2, 30, tzinfo=datetime.timezone.utc))
        self.assertIn('January 20, 2000.', citations(early, self.accessed)['chicago'])

    def test_bibtex_escapes_special_characters(self):
        bibtex = citations(message(title='Fixes & 50% more {mana}_now'), self.accessed)['bibtex']
        self.assertIn(r'title        = {{Fixes \& 50\% more \{mana\}\_now}},', bibtex)
