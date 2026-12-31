"""
The plain-text view of a patch message, numbered line by line so one change can be linked to and cited.

Line N here is line N of the .txt download (the same text_as_written): lines end at CRLF, LF or a lone CR, and a
newline at the very end doesn't start another line, as in a text editor or str.splitlines. Each line is a span with
the id L<N> holding a link to #L<N>; the number is drawn by CSS from the link's data-line, so copying the text with
the mouse never copies the numbers. The text keeps its newlines, so the pre's text is the message as written. A
line that a note about lines starts on has a dagger after its number, drawn the same way, linked to the note.
"""
import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

_LINE_END = re.compile(r'\r\n|\r|\n')


def text_lines(text: str | None) -> list[str]:
    """The lines of the text, without their line endings, numbered from 1 in the order given."""
    if not text:
        return []
    lines = _LINE_END.split(text)
    if lines[-1] == '':  # the text ends with a newline
        lines.pop()
    return lines


def note_mark(notes) -> str:
    """
    The dagger after a line's number for the notes about lines that start on it: a link to the first note, drawn
    by CSS from data-mark so it's never copied with the text. Its name says which lines and how many notes.
    """
    first = notes[0]
    count = f'{len(notes)} notes' if len(notes) > 1 else 'A note'
    label = escape(f'{count} on {first.lines_label}')
    return (f'<a class="pl-note" href="#{first.note_id}" data-mark="\u2020" aria-label="{label}"'
            f' title="{label}" tabindex="-1"></a>')


@register.filter
def numbered_lines(text, marks=None):
    """
    The text's lines as HTML for inside a <pre>, each with an id and a link to itself. marks is the notes about
    lines (PatchLineNote, as a list), or an object with .notes and .headings (the numbers of the lines that head a
    section, marked pl-heading; their characters are as written). A line notes start on gets a dagger linked to
    the note.
    """
    line_notes = getattr(marks, 'notes', marks)
    headings = getattr(marks, 'headings', set())
    starting = {}
    for note in line_notes or []:
        starting.setdefault(note.first_line, []).append(note)
    lines = text_lines(text)
    ends_with_newline = bool(text) and text.endswith(('\n', '\r'))
    html = []
    for number, line in enumerate(lines, start=1):
        newline = '\n' if number < len(lines) or ends_with_newline else ''
        # Only the first number is in the tab order; the page's script moves it (a roving tabindex)
        tabindex = '' if number == 1 else ' tabindex="-1"'
        heading = ' pl-heading' if number in headings else ''
        html.append(f'<span class="pl-line{heading}" id="L{number}"><a class="pl-num" href="#L{number}" data-line="{number}"'
                    f' aria-label="Line {number}"{tabindex}></a>'
                    f'{note_mark(starting[number]) if number in starting else ""}{escape(line)}{newline}</span>')
    return mark_safe(''.join(html))


@register.filter
def line_count(text):
    return len(text_lines(text))
