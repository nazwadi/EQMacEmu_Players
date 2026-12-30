from django.test import RequestFactory, SimpleTestCase, override_settings

from accounts.views import safe_next_url


@override_settings(ALLOWED_HOSTS=['testserver', 'www.example.com'])
class SafeNextUrlTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get('/accounts/login/')

    def test_pages_on_this_site_are_kept(self):
        self.assertEqual(safe_next_url(self.request, '/patch/view/2000-04-10-1'), '/patch/view/2000-04-10-1')
        self.assertEqual(safe_next_url(self.request, ' /patch/?q=fear '), '/patch/?q=fear')
        self.assertEqual(safe_next_url(self.request, 'http://testserver/patch/'), 'http://testserver/patch/')

    def test_other_sites_and_tricks_are_refused(self):
        for url in ('https://evil.example.org/', '//evil.example.org/', 'javascript:alert(1)', '\\\\evil.example.org',
                    'http://www.example.com/patch/', '', None, '   '):
            self.assertIsNone(safe_next_url(self.request, url), url)

    def test_https_site_refuses_plain_http(self):
        request = RequestFactory().get('/accounts/login/', secure=True)
        self.assertIsNone(safe_next_url(request, 'http://testserver/patch/'))
        self.assertEqual(safe_next_url(request, '/patch/'), '/patch/')
