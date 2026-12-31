"""
The plain-text view of a patch message, numbered line by line so one change can be linked to and cited.

Line N here is line N of the .txt download (the same text_as_written): lines end at CRLF, LF or a lone CR, and a
newline at the very end doesn't start another line, as in a text editor or str.splitlines. Each line is a span with
the id L<N> holding a link to #L<N>; the number is drawn by CSS from the link's data-line, so copying the text with
the mouse never copies the numbers. The text keeps its newlines, so the pre's text is the message as written.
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


@register.filter
def numbered_lines(text):
    """The text's lines as HTML for inside a <pre>, each with an id and a link to itself."""
    lines = text_lines(text)
    ends_with_newline = bool(text) and text.endswith(('\n', '\r'))
    html = []
    for number, line in enumerate(lines, start=1):
        newline = '\n' if number < len(lines) or ends_with_newline else ''
        # Only the first number is in the tab order; the page's script moves it (a roving tabindex)
        tabindex = '' if number == 1 else ' tabindex="-1"'
        html.append(f'<span class="pl-line" id="L{number}"><a class="pl-num" href="#L{number}" data-line="{number}"'
                    f' aria-label="Line {number}"{tabindex}></a>{escape(line)}{newline}</span>')
    return mark_safe(''.join(html))


@register.filter
def line_count(text):
    return len(text_lines(text))
