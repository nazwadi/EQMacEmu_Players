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
            '“1999 04 29 2.” Patch message dated April 29, 1999. Example Archive. Accessed December 28, 2026. '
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


@override_settings(SITE_URL='https://www.example.com/', SITE_NAME='Example Archive')
class SourceAndDateTests(SimpleTestCase):
    """The citation says what the archive knows: the earliest known copy, and what the date is when that's known."""
    accessed = datetime.date(2026, 12, 28)

    def cite(self, **extra):
        msg = message(title='October 28, 1999  7:00am', slug='1999-10-28-1',
                      day=datetime.datetime(1999, 10, 28, 7, 0, tzinfo=datetime.timezone.utc))
        for name, value in extra.items():
            setattr(msg, name, value)
        return citations(msg, self.accessed)

    def test_the_credited_source_is_the_earliest_known_copy(self):
        source = SimpleNamespace(name='Usenet, alt.games.everquest', translated_from='')
        cited = self.cite(credited_source=source)
        self.assertEqual(cited['chicago'],
                         '“October 28, 1999 7:00am.” Patch message dated October 28, 1999; earliest known copy: '
                         'Usenet, alt.games.everquest. Example Archive. Accessed December 28, 2026. '
                         'https://www.example.com/patch/view/1999-10-28-1.')
        self.assertIn('earliest known copy: Usenet, alt.games.everquest', cited['bibtex'])
        self.assertNotIn('first published', cited['chicago'])

    def test_a_translation_says_so(self):
        source = SimpleNamespace(name='jcss.net', translated_from='Japanese')
        self.assertIn('earliest known copy: jcss.net, translated from Japanese', self.cite(credited_source=source)['chicago'])

    def test_no_source_says_nothing_about_one(self):
        self.assertNotIn('copy', self.cite(credited_source=None)['chicago'])

    def test_the_date_basis_only_when_known(self):
        self.assertIn('dated October 28, 1999, the day it was posted. Example', self.cite(date_basis='posted')['chicago'])
        self.assertIn('dated October 28, 1999, the day the change went live', self.cite(date_basis='live')['chicago'])
        self.assertIn('dated October 28, 1999. Example', self.cite(date_basis='unknown')['chicago'])

    def test_spaces_in_the_title_are_collapsed(self):
        self.assertIn('“October 28, 1999 7:00am.”', self.cite()['chicago'])
