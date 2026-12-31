r"""
The formatted view of a patch message.

Patch messages are plain text, not markdown written for the site, and three of markdown's rules lose their
characters: underscores inside words (interface files like EQUI_BuffWindow.xml) become italics, a pair of backticks
(names like Rak`Ashiir and Neh`Ashiir) becomes a code span, and a backslash before punctuation (Windows paths such as
\EverQuest\uifiles\) is read as an escape. No patch message uses any of them as markdown, so each is swapped for a
placeholder of letters before rendering and put back after; a line of underscores shows as written, not as a rule.
Escaping them instead wouldn't work in the code blocks that lines indented four spaces become, where an escape
shows as written.

The formatted view must not change a message's structure either. Each line break in the original stays a line break
(markdown would run consecutive lines together into one paragraph), and list items the original separates with a
blank line stay separate lists: markdown would join them into one list, so a dash line after a blank line read as
another item of the list above it (October 28, 1999's "Misses" chat-filter line became a third clipping-plane rule).
"""
import re

from django import template
from django.template.defaultfilters import stringfilter
from django.utils.safestring import mark_safe

import markdown2

from items.templatetags.markdown_extras import MARKDOWN_EXTRAS

register = template.Library()

# Lowercase letters only, so markdown treats each as part of a word (and header ids keep it as it is)
PLACEHOLDERS = {
    '\\': 'zqxbackslashzqx',
    '_': 'zqxunderscorezqx',
    '`': 'zqxbacktickzqx',
    # Text in angle brackets (/split <plat> <gold>, <name>) is part of the message, not HTML to pass through, and
    # square brackets followed by parentheses ([on/off](on by default)) aren't a link
    '<': 'zqxlessthanzqx',
    '[': 'zqxbracketzqx',
}
_RESTORE = re.compile('|'.join(PLACEHOLDERS.values()))
_CHARACTER = {placeholder: character for character, placeholder in PLACEHOLDERS.items()}
_CHARACTER['zqxlessthanzqx'] = '&lt;'  # put back into HTML, so as an entity

_BULLET = re.compile(r'^\s{0,3}[-*+]\s')
_NUMBERED = re.compile(r'^(\s{0,3})(\d+)([.)])(\s)')
# An HTML comment between two lists ends the first, so the second starts a list of its own
_LIST_BREAK = '<!-- -->'
EXTRAS = list(MARKDOWN_EXTRAS) + ['break-on-newline']


def _is_item(line):
    return bool(_BULLET.match(line) or _NUMBERED.match(line))


def _keep_structure(text):
    """The text with its structure kept: a list break between list items a blank line separates, and a blank line
    before a list that follows a line of text (markdown only starts a list after a blank line). A line that starts
    with a number is a numbered item only when it is 1, or follows the item numbered one less; otherwise it is a
    wrapped line ("increased to" / "250. Their piercing skill cap"), and its full stop is escaped so it stays text."""
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out = []
    last_number = None  # the number of the last numbered item, while its list goes on
    for line in lines:
        numbered = _NUMBERED.match(line)
        if numbered:
            number = int(numbered.group(2))
            if number == 1 or (last_number is not None and number == last_number + 1):
                last_number = number
            else:
                line = _NUMBERED.sub(lambda m: f'{m.group(1)}{m.group(2)}\\{m.group(3)}{m.group(4)}', line, count=1)
                numbered = None
        elif line.strip() and not line.startswith((' ', '\t')):
            last_number = None
        if (numbered or _BULLET.match(line)) and out:
            previous = out[-1]
            if previous.strip() == '':
                earlier = next((x for x in reversed(out) if x.strip()), '')
                # A numbered item that continues its list (2 after 1) stays in that list; markdown would restart
                # a new list at 1
                continues = numbered is not None and int(numbered.group(2)) != 1
                if _is_item(earlier) and not continues:
                    out.extend([_LIST_BREAK, ''])
            elif not _is_item(previous) and not previous.startswith((' ', '\t')):
                out.append('')
        out.append(line)
    return '\n'.join(out).strip()


@register.filter
@stringfilter
def render_patch_markdown(value):
    if _RESTORE.search(value):
        raise ValueError("the message contains a placeholder render_patch_markdown uses")
    for character, placeholder in PLACEHOLDERS.items():
        value = value.replace(character, placeholder)
    html = markdown2.markdown(_keep_structure(value), extras=EXTRAS)
    return mark_safe(_RESTORE.sub(lambda m: _CHARACTER[m.group(0)], html))
