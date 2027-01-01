"""
A message's sections, found in its plain text: listed above the text, each linked to its line, and the heading
lines marked in bold gold with their characters as written.
"""
import random
import string
from types import SimpleNamespace

from django.template.loader import get_template
from django.test import SimpleTestCase

from patch import views
from patch.sections import heading_lines
from patch.templatetags.patch_lines import numbered_lines, text_lines


def names(text):
    return [name for _, name, _ in heading_lines(text)[0]]


class HeadingTests(SimpleTestCase):
    def test_starred_lines(self):
        self.assertEqual(names('*Spells*\n\n- Fixed.\n\n** Item Changes **\n\n- Fixed too.\n\n~** Highlights **~\n\n- A'),
                         ['Spells', 'Item Changes', 'Highlights'])

    def test_more_stars_is_the_higher_level(self):
        found, _ = heading_lines('***Patch Day***\n\n*Spells*\n\n- Fixed a spell.')
        self.assertEqual([(name, level) for _, name, level in found], [('Patch Day', 0), ('Spells', 1)])

    def test_an_underlined_line_and_its_rule(self):
        found, styled = heading_lines('Intro text that is long enough.\n\nReturn of the Casino\n-----------\n\n'
                                      'The casino is back in Shadowhaven for everyone.')
        self.assertEqual([(i, name) for i, name, _ in found], [(2, 'Return of the Casino')])
        self.assertEqual(styled, {2, 3})

    def test_short_lines_standing_alone_over_their_content(self):
        self.assertEqual(names('Highlights\n\n- Corrected several issues with the pet window.\n\nItems\n\n- A sword.'),
                         ['Highlights', 'Items'])

    def test_a_label_over_its_list(self):
        self.assertEqual(names('Spell Changes:\n- Lich now gives more mana.\n\nThis patch includes:\n- Fixes.'),
                         ['Spell Changes'])

    def test_what_isnt_a_heading(self):
        for text in ('Greetings everyone!\n\nThe servers will be down for an hour this morning.',
                     'Thanks!\n\nSee you in Norrath, where the servers will be up again soon.',
                     'Send us an email at: eqtesting@example.com\n\nWith a description of the problem you see.',
                     'Dear players\n\nJohn Smedley',
                     'EQUI_HtmlWnd.xml\n\n- Changed the window.',
                     '- The EverQuest Team',
                     '** IT IS IMPORTANT THAT YOU PETITION **\n** WITHIN 5 DAYS OF THE PATCH! **',
                     'A sentence that goes on for a while and stops.\n\nAnother line of text that follows it here.'):
            self.assertEqual(names(text), [], text)


class RobustnessTests(SimpleTestCase):
    """Nothing a message's text could hold breaks the sections or the lines they link to."""

    def check(self, text):
        found, styled = heading_lines(text)
        count = len(text_lines(text))
        for index, name, level in found:
            self.assertTrue(0 <= index < count, repr(text))
            self.assertTrue(name.strip(), repr(text))
            self.assertGreaterEqual(level, 0)
        self.assertTrue(all(0 <= index < count for index in styled), repr(text))
        self.assertTrue({index for index, _, _ in found} <= styled, repr(text))
        numbered_lines(text, SimpleNamespace(notes=[], headings={index + 1 for index in styled}))

    def test_empty_and_odd_texts(self):
        for text in (None, '', ' ', '\n', '\r\n\r\n', '\r', '\t*Spells*\t', '*', '**', '***', '* *', '*:*', '** **',
                     '-', '--', '---', '-- --', '[]', '[ ]', '====', '~~', '~**~', '1.', '1. ', 'a.', ':', '! !',
                     '*Spells*', '*Spells*\n', '\n\n*Spells*\n\n', 'Highlights', 'Highlights\n-----',
                     '-----\nHighlights\n-----', '-----\n-----', '*' * 500, 'x' * 5000, 'Ünïcødé Sëctíøn\n\n- ä',
                     '<script>alert(1)</script>\n\n- x', '*<b>Bold</b>*\n\n- Fixed the problem we saw.'):
            self.check(text)

    def test_random_texts(self):
        # Lines made of the characters and shapes the rules look for, in random order, mixed line endings
        pieces = ['*Spells*', '** Items **', '***', '-----', '=====', '____', '- item', '-- sub', '--- sub',
                  '* item', '1. one', '2. two', '3) three', 'a. letter', 'Highlights', 'Spell Changes:',
                  '- The EverQuest Team', '-- Absor', 'Greetings everyone!', 'Return of the Casino', '[News]',
                  '~** Big **~', 'A longer sentence of ordinary text that goes on.', '', '', '   ', '\t- tab',
                  'EQUI_Window.xml', 'http://example.com', 'Key = value', '*unclosed', 'closed*', ':']
        rng = random.Random(20261231)
        for _ in range(3000):
            lines = [rng.choice(pieces + [''.join(rng.choice(string.printable) for _ in range(rng.randint(0, 12)))])
                     for _ in range(rng.randint(0, 25))]
            self.check(rng.choice(['\n', '\r\n', '\r']).join(lines))


class PageTests(SimpleTestCase):
    page = property(lambda self: get_template('patch/view_patch_message.html').template.source)

    def test_the_sections_are_listed_above_the_text_and_link_to_their_lines(self):
        self.assertIn('{% if sections|length >= 3 %}', self.page)
        self.assertLess(self.page.index('class="message-sections"'), self.page.index('id="patch-lines"'))
        self.assertIn('href="#L{{ section.line }}" class="section-link"', self.page)

    def test_heading_lines_are_marked_with_their_characters_as_written(self):
        html = numbered_lines('*Spells*\n- Fixed.', SimpleNamespace(notes=[], headings={1}))
        self.assertIn('<span class="pl-line pl-heading" id="L1">', html)
        self.assertIn('*Spells*', html)
        self.assertIn('<span class="pl-line" id="L2">', html)
        self.assertIn('.pl-lines .pl-line.pl-heading { color: var(--accent-color); font-weight: 700; }', self.page)

    def test_the_header_block_moves_the_line_numbers_by_four(self):
        source = open(views.__file__).read()
        self.assertIn("offset = 4 if patch_message.header else 0", source)

    def test_no_formatted_tab(self):
        self.assertNotIn('markdown-tab', self.page)
        self.assertNotIn('?view=formatted', self.page)

    def test_wide_screens_put_the_sections_beside_the_text(self):
        self.assertIn('<div class="text-and-sections{% if sections|length >= 3 %} has-sections{% endif %}">', self.page)
        wide = self.page[self.page.index('@media (min-width: 1800px)'):]
        wide = wide[:wide.index('/* Plain text styling */')]
        self.assertIn('position: sticky', wide)
        # The hint sits over the text's column, so the sections and the text start level
        self.assertIn('.text-and-sections.has-sections #patch-text { display: contents; }', wide)
        self.assertIn('.text-and-sections.has-sections .pl-toolbar { grid-row: 1; }', wide)
        self.assertIn('.patch-plaintext.pl-lines { font-size: 16px; }', wide)
        self.assertIn('.message-page.container-fluid.no-sections { max-width: 1456px; }', wide)


class CalmerPagesTests(SimpleTestCase):
    """The owner's rule, simple and calm: say less before the content, and nothing that isn't known."""

    def test_the_date_key_only_on_lists_with_a_marked_date(self):
        from patch.templatetags.patch_dates import has_date_marks
        self.assertFalse(has_date_marks([SimpleNamespace(date_basis='unknown'), {'release': True}]))
        self.assertTrue(has_date_marks([SimpleNamespace(date_basis='unknown'), SimpleNamespace(date_basis='live')]))
        self.assertFalse(has_date_marks(None))
        for name in ('patch/listing.html', 'patch/front.html', 'patch/index.html'):
            self.assertIn('|has_date_marks %}', get_template(name).template.source, name)

    def test_the_message_header_says_nothing_of_an_unknown_date_basis(self):
        page = get_template('patch/view_patch_message.html').template.source
        self.assertNotIn("isn't known", page)
        self.assertIn('dated the day the change went live', page)
        self.assertIn('dated the day the message was posted', page)

    def test_topics_are_a_quiet_line(self):
        page = get_template('patch/view_patch_message.html').template.source
        self.assertIn('class="small mb-0 header-topics"', page)
        self.assertNotIn('badge-tag', page)

    def test_one_link_style_in_the_header(self):
        page = get_template('patch/view_patch_message.html').template.source
        self.assertIn('.header-meta a, .header-topics a, .provenance-summary a:not(.badge-patch-type), header .other-dates a {', page)
        self.assertIn('text-decoration: underline solid rgba(212, 184, 102, 0.45)', page)
        self.assertNotIn('underline dotted', page)

    def test_one_frame_and_a_plain_month_list(self):
        page = get_template('patch/view_patch_message.html').template.source
        self.assertIn('.message-page.container-fluid { background-color: transparent; box-shadow: none; }', page)
        self.assertIn('border: 0 !important; border-bottom: 1px solid var(--border-color) !important;', page)

    def test_one_frame_on_every_page(self):
        from django.conf import settings
        css = (settings.BASE_DIR / 'static/css/main.css').read_text()
        self.assertIn('.main-content > .container,\n.main-content > .container-fluid {\n    background-color: transparent;', css)
        self.assertIn('--bs-link-color: #d4b866;', css)
        self.assertIn('@media print', css)

    def test_a_shorter_top_on_year_pages(self):
        page = get_template('patch/listing.html').template.source
        self.assertIn('<div class="listing-bar small mb-2">', page)
        self.assertIn('<a href="#{{ month.anchor }}">{{ month.month }}</a>', page)
        # Hide context is on the count line it acts on
        counts = page[page.index('<span class="listing-counts">'):]
        self.assertLess(counts.index('id="toggle-context"'), counts.index('</p>'))


class SearchTests(SimpleTestCase):
    """Titles in the words people search with, and a description of each message from its own record."""

    def message(self, title, patch_type='patch', **more):
        from patch.models import PatchMessage
        import datetime
        return PatchMessage(title=title, patch_type=patch_type, patch_date=datetime.datetime(2000, 1, 20, 7, 0),
                            body_plaintext=more.get('body', ''), header=more.get('header', ''))

    def test_search_titles(self):
        self.assertEqual(self.message('January 20, 2000  7:00am').search_title,
                         'EverQuest Patch Notes: January 20, 2000 7:00am')
        self.assertEqual(self.message('Hotfix Notes: December 8, 2026', 'hotfix').search_title,
                         'EverQuest Hotfix Notes: December 8, 2026')
        self.assertEqual(self.message('June 12, 2002  News Story', 'news').search_title,
                         'EverQuest News: June 12, 2002 News Story')
        self.assertEqual(self.message('Follow-Up to the Error (January 18, 2006):', 'news').search_title,
                         'EverQuest News: Follow-Up to the Error (January 18, 2006)')
        self.assertEqual(self.message('Hotfix for July 8, 2010', 'hotfix').search_title, 'EverQuest Hotfix for July 8, 2010')

    def test_descriptions(self):
        from patch.views import message_description
        m = self.message('January 20, 2000 7:00am')
        self.assertEqual(message_description(m, ['Announcements', 'Spells'], 'eqic.net'),
                         'EverQuest patch notes from January 20, 2000: Announcements, Spells. Earliest copy found: eqic.net.')
        m = self.message('x', 'hotfix', body='--------\nJan 20\n--------\n\nFixed   a crash\nin the bazaar.', header='Jan 20')
        self.assertEqual(message_description(m, [], ''), 'EverQuest hotfix notes from January 20, 2000: Fixed a crash in the bazaar.')
        self.assertEqual(message_description(m, ['Hotfix'], ''), 'EverQuest hotfix notes from January 20, 2000: Fixed a crash in the bazaar.')
        long = message_description(self.message('x', body='word ' * 100), [], 'eqic.net')
        self.assertLessEqual(len(long), 160)
        self.assertTrue(long.endswith('…'))
        self.assertNotIn('eqic.net', long)

    def test_link_previews(self):
        base = get_template('base.html').template.source
        self.assertIn('<meta property="og:url" content="{{ SITE_ORIGIN }}{{ request.path }}">', base)
        self.assertIn('{% else %}{{ SITE_ORIGIN }}{{ og_static }}{% endif %}', base)
        self.assertNotIn('request.get_host', base)
        page = get_template('patch/view_patch_message.html').template.source
        self.assertIn('{% block og_title %}{{ patch_message.search_title }}{% endblock %}', page)
        self.assertIn('{% block og_description %}{{ meta_description }}{% endblock %}', page)
        self.assertIn('{% block og_title %}{{ search_title }}{% endblock %}', get_template('patch/listing.html').template.source)

    def test_site_origin_has_no_trailing_slash(self):
        from django.test import RequestFactory, override_settings
        from EQMacEmu_Players.context_processors import site_context
        with override_settings(SITE_URL='https://www.example.org/'):
            self.assertEqual(site_context(RequestFactory().get('/'))['SITE_ORIGIN'], 'https://www.example.org')

    def test_breadcrumbs(self):
        import json
        from django.test import override_settings
        from patch.citation import breadcrumbs
        with override_settings(SITE_URL='https://www.example.org/'):
            text = breadcrumbs(('Patch Archive', '/patch/'), ('2000', '/patch/year/2000/'), ('</script> & <b>', '/x'))
        self.assertNotIn('<', text)
        self.assertNotIn('&', text)
        data = json.loads(text)
        self.assertEqual(data['@type'], 'BreadcrumbList')
        self.assertEqual([i['position'] for i in data['itemListElement']], [1, 2, 3])
        self.assertEqual(data['itemListElement'][1]['item'], 'https://www.example.org/patch/year/2000/')
        self.assertEqual(data['itemListElement'][2]['name'], '</script> & <b>')

    def test_no_published_time_claim(self):
        page = get_template('patch/view_patch_message.html').template.source
        self.assertNotIn('<meta property="article:published_time"', page)
        self.assertIn('<time datetime="{{ patch_message.patch_date|written_iso }}">', page)

    def test_beta_phases(self):
        import datetime
        from patch.models import PatchMessage
        def phase(day):
            m = PatchMessage(expansion='beta', patch_date=datetime.datetime(*day, tzinfo=datetime.timezone.utc))
            return (m.beta_phase or {}).get('name')
        self.assertEqual(phase((1998, 7, 7)), 'before Phase 2')
        self.assertIsNone(phase((1998, 9, 8)))  # the week Phase 2 began
        self.assertEqual(phase((1998, 10, 17)), 'Phase 2')
        self.assertEqual(phase((1999, 1, 18, 19, 30)), 'Phase 3')
        self.assertEqual(phase((1999, 1, 20)), 'Phase 3 (the 3.0 and 3.5 servers)')
        self.assertEqual(phase((1999, 3, 11)), 'Phase 4')
        self.assertIsNone(PatchMessage(expansion='classic', patch_date=datetime.datetime(
            1999, 3, 11, tzinfo=datetime.timezone.utc)).beta_phase)

    def test_importer_labels_the_beta(self):
        import datetime
        from patch.management.commands.import_patches import get_expansion
        self.assertEqual(get_expansion(datetime.datetime(1999, 3, 15)), 'beta')
        self.assertEqual(get_expansion(datetime.datetime(1999, 3, 16)), 'classic')

    def test_search_title_says_everquest_once(self):
        from patch.models import PatchMessage
        title = 'EverQuest Third Anniversary State of the Game, Part 2: March 15, 2002'
        self.assertEqual(PatchMessage(title=title, patch_type='developer_post').search_title, title)
