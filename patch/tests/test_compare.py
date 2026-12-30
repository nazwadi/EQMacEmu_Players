import datetime
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse

from patch import compare
from patch.compare import compare_texts, summary, version_group


def message(pk, slug, variant_of_id=None, text=''):
    return SimpleNamespace(
        pk=pk, slug=slug, variant_of_id=variant_of_id, title=f'Message {slug}', header='', body_plaintext=text,
        patch_date=datetime.datetime(2000, 4, 10, tzinfo=datetime.timezone.utc), credited_source=None,
        get_absolute_url=lambda: f'/patch/view/{slug}', other_versions=lambda: [],
    )


def marked(segments):
    return [s.text for s in segments if s.only]


class CompareTextsTests(SimpleTestCase):
    def test_line_wrapping_is_ignored_by_default(self):
        result = compare_texts('The quick brown\nfox jumps', 'The quick\nbrown fox  jumps')
        self.assertTrue(result['same_words'])
        self.assertEqual(result['passages'], 0)
        self.assertEqual(marked(result['left']) + marked(result['right']), [])
        self.assertEqual(summary(result, False),
                         'The words are the same; the texts differ only in line wrapping or spacing.')

    def test_each_text_keeps_its_own_line_breaks(self):
        a, b = 'one two\nthree', 'one\ntwo three four'
        result = compare_texts(a, b)
        self.assertEqual(''.join(s.text for s in result['left']), a)
        self.assertEqual(''.join(s.text for s in result['right']), b)
        self.assertEqual(marked(result['right']), ['four'])

    def test_changed_words_are_marked_on_each_side(self):
        result = compare_texts('recast time lowered', 'casting time lowered now')
        self.assertEqual(marked(result['left']), ['recast'])
        self.assertEqual(marked(result['right']), ['casting', 'now'])
        self.assertEqual(summary(result, False),
                         '2 passages differ: 1 word only in the first version, 2 only in the second.')

    def test_windows_line_endings_count_as_the_same(self):
        result = compare_texts('a\r\nb', 'a\nb', keep_spacing=True)
        self.assertTrue(result['identical'])
        self.assertEqual(summary(result, True), 'The two texts are identical.')

    def test_keeping_spacing_shows_line_break_differences(self):
        result = compare_texts('one two', 'one\ntwo', keep_spacing=True)
        (left,), (right,) = [s for s in result['left'] if s.only], [s for s in result['right'] if s.only]
        self.assertTrue(left.spacing and right.spacing)
        self.assertEqual(left.text, '·')
        self.assertEqual(right.text, '↵\n')
        self.assertEqual(result['lines_differing'], 2)
        self.assertTrue(summary(result, True).startswith('2 lines differ.'))

    def test_empty_text(self):
        result = compare_texts(None, 'new')
        self.assertEqual(result['left'], [])
        self.assertEqual(marked(result['right']), ['new'])


class VersionGroupTests(SimpleTestCase):
    def test_a_message_and_its_versions_share_a_group(self):
        main, version = message(1, 'a'), message(2, 'b', variant_of_id=1)
        self.assertEqual(version_group(main), version_group(version))
        self.assertNotEqual(version_group(message(3, 'c')), version_group(version))


class CompareViewTests(SimpleTestCase):
    def get(self, found, path='/patch/compare/a/b/', **params):
        request = RequestFactory().get(path, params)
        request.user = AnonymousUser()
        with mock.patch.object(compare, '_find', side_effect=found):
            return compare.compare(request, 'a', 'b')

    def test_not_versions_of_each_other_is_404(self):
        with self.assertRaises(Http404):
            self.get([(message(1, 'a'), None), (message(2, 'b'), None)])

    def test_same_message_twice_is_404(self):
        m = message(1, 'a')
        with self.assertRaises(Http404):
            self.get([(m, None), (m, None)])

    def test_earlier_address_redirects(self):
        response = self.get([(None, 'new-a'), (message(2, 'b'), None)], spacing='keep')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], reverse('patch:compare', args=['new-a', 'b']) + '?spacing=keep')

    def test_page_escapes_and_marks_the_differences(self):
        a = message(1, 'a', text='Use <script>alert(1)</script> here')
        b = message(2, 'b', variant_of_id=1, text='Use <b>bold</b> here')
        html = self.get([(a, None), (b, None)]).content.decode()
        self.assertNotIn('<script>alert', html)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', html)
        self.assertIn('<del><span class="visually-hidden">[only in the first version: </span>', html)
        self.assertIn('<ins><span class="visually-hidden">[only in the second version: </span>&lt;b&gt;bold&lt;/b&gt;', html)
        self.assertIn('1 passage differs', html)

    def test_compare_address(self):
        self.assertEqual(reverse('patch:compare', kwargs={'slug_a': '2000-04-11-1', 'slug_b': '2000-04-10-1'}),
                         '/patch/compare/2000-04-11-1/2000-04-10-1/')
