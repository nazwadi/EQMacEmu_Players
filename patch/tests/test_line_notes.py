"""Notes about particular lines (PatchLineNote): the dagger on the lines, the checks, and migration 0080's guards."""
import importlib
from types import SimpleNamespace

from django.template.loader import get_template
from django.test import SimpleTestCase

from patch.models import PatchLineNote, PatchMessage, PatchSource
from patch.templatetags.patch_lines import numbered_lines

added = importlib.import_module('patch.migrations.0080_line_notes')


def message(body='One\nTwo "Misses" here\nThree\n', header='', notes='A note about line 2.'):
    return PatchMessage(slug='1999-10-28-1', title='T', header=header, body_plaintext=body, source_notes=notes)


def note(first=2, last=2, quote='"Misses"', msg=None, source=None):
    line_note = PatchLineNote(first_line=first, last_line=last, quote=quote)
    line_note.patch_message = msg or message()
    if source:
        line_note.source = source
    return line_note


class DaggerTests(SimpleTestCase):
    def test_the_first_line_gets_a_dagger_linked_to_the_note(self):
        html = numbered_lines('One\nTwo\nThree', [note(2, 3)])
        self.assertEqual(html.count('class="pl-note"'), 1)
        line2 = html[html.index('id="L2"'):html.index('id="L3"')]
        self.assertIn('<a class="pl-note" href="#note-message" data-mark="†" aria-label="A note on lines 2–3"', line2)

    def test_the_dagger_is_drawn_not_written(self):
        html = numbered_lines('One\nTwo', [note(2, 2)])
        self.assertIn('></a>Two', html)  # the link is empty: nothing to copy with the text

    def test_several_notes_on_a_line_share_one_dagger(self):
        source = PatchSource(position=1, note='Lacks it.')
        source.id = 7
        html = numbered_lines('One\nTwo', [note(2, 2), note(2, 2, source=source)])
        self.assertEqual(html.count('class="pl-note"'), 1)
        self.assertIn('aria-label="2 notes on line 2"', html)

    def test_no_notes_no_daggers(self):
        self.assertNotIn('pl-note', numbered_lines('One\nTwo'))


class NoteTests(SimpleTestCase):
    def test_labels_and_links(self):
        self.assertEqual((note(2, 2).lines_label, note(2, 2).lines_hash), ('line 2', '#L2'))
        self.assertEqual((note(5, 9).lines_label, note(5, 9).lines_hash), ('lines 5–9', '#L5-L9'))

    def test_the_note_it_points_to(self):
        self.assertEqual((note().note_id, note().note_text), ('note-message', 'A note about line 2.'))
        source = PatchSource(position=3, note='Lacks the line.')
        source.id = 4
        self.assertEqual((note(source=source).note_id, note(source=source).note_text),
                         ('note-source-3', 'Lacks the line.'))

    def test_problems(self):
        self.assertEqual(note().problem(), '')
        self.assertIn('no longer has', note(quote='Parry').problem())
        self.assertIn('not within', note(2, 9).problem())
        self.assertIn('empty', note(msg=message(notes='')).problem())

    def test_lines_count_the_header_box(self):
        msg = message(header='October 28th')
        self.assertEqual(note(6, 6, msg=msg).problem(), '')  # rule, header, rule, blank, One, Two


class MigrationTests(SimpleTestCase):
    def test_its_lines_are_the_pages_lines(self):
        from patch.templatetags.patch_lines import text_lines
        for msg in [message(), message(header='October 28th'), message(body='A\r\nB\r\n', header='H'),
                    message(body='', header='H'), message(body='')]:
            self.assertEqual(added.text_lines(msg), text_lines(msg.text_as_written))

    def test_every_entry_is_well_formed(self):
        for slug, first, last, quote, position in added.LINE_NOTES:
            self.assertRegex(slug, r'^\d{4}-\d{2}-\d{2}-\d+$')
            self.assertLessEqual(first, last, slug)
            self.assertTrue(quote.strip(), slug)
            self.assertTrue(position is None or position >= 0, slug)


class PageTests(SimpleTestCase):
    def test_the_page_marks_links_and_cites_the_lines(self):
        source = get_template('patch/view_patch_message.html').template.source
        self.assertIn('{{ text|numbered_lines:line_notes }}', source)
        self.assertIn('{{ line_notes_data|json_script:"line-notes-data" }}', source)
        self.assertIn('id="note-message"', source)
        self.assertIn('<li id="note-source-{{ copy.position }}">', source)
        self.assertIn("'A note on ' + listOfLines(n.lines) + whose + ': ' + n.text", source)
        # Round 2 B2: the copied citation itself says there's a note on the lines
        self.assertIn("see the archive's note", source)

    def test_the_links_after_a_note(self):
        from django.template.loader import render_to_string
        source = SimpleNamespace(id=4)
        notes = [SimpleNamespace(source_id=None, lines_hash='#L2', lines_label='line 2'),
                 SimpleNamespace(source_id=4, lines_hash='#L5-L9', lines_label='lines 5–9')]
        own = render_to_string('patch/includes/line_note_links.html', {'line_notes': notes, 'note_source': None})
        theirs = render_to_string('patch/includes/line_note_links.html', {'line_notes': notes, 'note_source': source})
        self.assertIn('<a href="#L2" class="line-note-link">Line 2</a>', own)
        self.assertNotIn('#L5', own)
        self.assertIn('<a href="#L5-L9" class="line-note-link">Lines 5–9</a>', theirs)
        self.assertNotIn('#L2"', theirs)


class ReferenceTests(SimpleTestCase):
    """A message referring to another (PatchReference), with its words as evidence."""

    def reference(self, first=9, last=10, quote='The Feign Death changes which were mentioned on November 16th are '
                                                   'now live.'):
        from patch.models import PatchReference
        referring = PatchMessage(slug='1999-12-01-1', header='',
                                 body_plaintext='\n' * 8 + '-The Feign Death changes which were mentioned on '
                                                           'November 16th are now \nlive.\n')
        referring.pk = 1
        referred = PatchMessage(slug='1999-11-16-1')
        referred.pk = 2
        ref = PatchReference(first_line=first, last_line=last, quote=quote)
        ref.from_message, ref.to_message = referring, referred
        return ref

    def test_the_words_may_run_over_lines(self):
        self.assertEqual(self.reference().problem(), '')
        self.assertEqual((self.reference().lines_label, self.reference().lines_hash), ('lines 9–10', '#L9-L10'))

    def test_problems(self):
        self.assertIn('no longer have', self.reference(quote='Monk').problem())
        self.assertIn('not within', self.reference(9, 40).problem())
        ref = self.reference()
        ref.to_message = ref.from_message
        self.assertIn('its own message', ref.problem())

    def test_the_migration_checks_the_same_words(self):
        refs = importlib.import_module('patch.migrations.0081_message_references')
        for from_slug, first, last, quote, to_slug in refs.REFERENCES:
            self.assertNotEqual(from_slug, to_slug)
            self.assertLessEqual(first, last)

    def test_both_pages_show_it(self):
        source = get_template('patch/view_patch_message.html').template.source
        self.assertIn('This message refers to:', source)
        self.assertIn('Referred to by:', source)
        self.assertIn('{{ ref.from_message.get_absolute_url }}{{ ref.lines_hash }}', source)
