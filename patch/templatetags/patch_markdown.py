r"""
The formatted view of a patch message.

Patch messages are plain text, not markdown written for the site, and three of markdown's rules lose their
characters: underscores inside words (interface files like EQUI_BuffWindow.xml) become italics, a pair of backticks
(names like Rak`Ashiir and Neh`Ashiir) becomes a code span, and a backslash before punctuation (Windows paths such as
\EverQuest\uifiles\) is read as an escape. No patch message uses any of them as markdown, so each is swapped for a
placeholder of letters before rendering and put back after; a line of underscores shows as written, not as a rule.
Escaping them instead wouldn't work in the code blocks that lines indented four spaces become, where an escape
shows as written. Everything else renders as it does with render_markdown.
"""
import re

from django import template
from django.template.defaultfilters import stringfilter
from django.utils.safestring import mark_safe

from items.templatetags.markdown_extras import markdown_to_html

register = template.Library()

# Lowercase letters only, so markdown treats each as part of a word (and header ids keep it as it is)
PLACEHOLDERS = {
    '\\': 'zqxbackslashzqx',
    '_': 'zqxunderscorezqx',
    '`': 'zqxbacktickzqx',
}
_RESTORE = re.compile('|'.join(PLACEHOLDERS.values()))
_CHARACTER = {placeholder: character for character, placeholder in PLACEHOLDERS.items()}


@register.filter
@stringfilter
def render_patch_markdown(value):
    if _RESTORE.search(value):
        raise ValueError("the message contains a placeholder render_patch_markdown uses")
    for character, placeholder in PLACEHOLDERS.items():
        value = value.replace(character, placeholder)
    return mark_safe(_RESTORE.sub(lambda m: _CHARACTER[m.group(0)], markdown_to_html(value)))
