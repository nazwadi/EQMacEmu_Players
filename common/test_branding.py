"""The navbar brand, favicons and link-preview card: SITE_NAME, SITE_TAGLINE and SITE_OG_IMAGE."""
import tempfile
from pathlib import Path
from unittest import skipUnless

from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings
from PIL import Image

from common.management.commands import make_og_card
from EQMacEmu_Players.context_processors import site_context


def _has_font():
    try:
        make_og_card.find_fonts()
        return True
    except Exception:
        return False


@override_settings(ALLOWED_HOSTS=['example.org'])
class BrandTemplateTests(SimpleTestCase):
    def render(self, template):
        request = RequestFactory().get('/', HTTP_HOST='example.org')
        request.user = AnonymousUser()
        context = {'request': request, **site_context(request)}
        return render_to_string(template, context, request=request)

    @override_settings(SITE_NAME='Example Archive', SITE_TAGLINE='Old game notes')
    def test_navbar_shows_name_and_tagline(self):
        html = self.render('includes/navbar.html')
        self.assertIn('<span class="site-brand-name">Example Archive</span>', html)
        self.assertIn('Old game notes</span>', html)
        self.assertIn('images/brand/emblem', html)

    @override_settings(SITE_TAGLINE='')
    def test_blank_tagline_is_left_out(self):
        self.assertNotIn('site-brand-tagline', self.render('includes/navbar.html'))

    def test_og_image_from_static_path(self):
        html = self.render('base.html')
        self.assertRegex(html, r'<meta property="og:image" content="http://example\.org/static/images/brand/og-card[^"]*\.png">')
        self.assertIn('<meta property="og:image:width" content="1200">', html)
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', html)
        self.assertIn('images/brand/favicon', html)

    @override_settings(SITE_OG_IMAGE='https://cdn.example.org/card.png')
    def test_og_image_from_full_address(self):
        self.assertIn('<meta property="og:image" content="https://cdn.example.org/card.png">', self.render('base.html'))


class MakeOgCardTests(SimpleTestCase):
    @skipUnless(_has_font(), 'no serif font installed')
    def test_card_size_and_long_names(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('EQ Archives', 'A Much Longer Name For Somebody Else\'s Site'):
                output = Path(folder) / 'card.png'
                call_command('make_og_card', output=str(output), name=name, tagline='A tagline', stdout=open('/dev/null', 'w'))
                self.assertEqual(Image.open(output).size, (1200, 630))

    def test_given_fonts_are_used(self):
        self.assertEqual(make_og_card.find_fonts('/x/Bold.ttf'), ('/x/Bold.ttf', '/x/Bold.ttf'))
        self.assertEqual(make_og_card.find_fonts('/x/Bold.ttf', '/x/Reg.ttf'), ('/x/Bold.ttf', '/x/Reg.ttf'))
