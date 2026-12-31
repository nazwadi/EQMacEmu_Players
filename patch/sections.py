"""
The sections of a patch message, found in its plain text: the lines that head a section, written with asterisks
(*Spells*, ** Item Changes **), underlined with a rule, or standing alone over their content ("Highlights").

The page lists a message's sections above its text, each linked to its line, and marks the heading lines in bold
gold. Nothing here changes the text: the lines are shown with every character as written.
"""
import re

# --- What a line is ---------------------------------------------------------------------------------------------

_RULE = re.compile(r'^\s*([-=_*~#])\1{2,}\s*$')
# *Spells*, ** Item Changes **, ***Patch Day***, *Spells:*, *Spells*:
_STARRED = re.compile(r'^\s*~?(\*+)\s*([^*\s][^*]*?)\s*(\*+)~?\s*(:?)\s*$')  # ~** Highlights **~ too
# *** Quests (stars before only)
_STARS_BEFORE = re.compile(r'^\s*(\*{2,})\s*([^*\s][^*]*?)\s*$')
# --Live Updates--, == Items ==, [Kunark News Release]
_WRAPPED = re.compile(r'^\s*(?:-{2,}|={2,}|\[)\s*([^-=\[\]\s][^\[\]]*?)\s*(?:-{2,}|={2,}|\])\s*$')
_BULLET = re.compile(r'^(\s*)([-*•·])\s+(\S.*)$')
# -- and --- mark items under the item above (patcher notes: "- Begin the Hero's Journey!" / "--- All players...")
_DASHES = re.compile(r'^(\s*)(-{2,5})\s+(\S.*)$')
_TIGHT_BULLET = re.compile(r'^(\s*)-(?=[A-Z"\'(])(\S.*)$')  # -Various keyboard fixes
_TIGHT_OTHER = re.compile(r'^(\s*)-(?=[0-9/])(\S.*)$')  # -100 new abilities, -/guidehelp: among items only
_NUMBERED = re.compile(r'^(\s*)(\d{1,2})([.)])\s+(\S.*)$')
_SIGNATURE = re.compile(r'^\s*(?:-{1,2}|~|—)?\s*(?:The\s+)?(?:EverQuest|EQ)\b[^.!?]*\bTeam\s*$', re.I)
_END_PUNCTUATION = re.compile(r'[.!?,;]["\')\]]*$')
# Greetings and sign-offs on a line of their own aren't headings
_GREETING = re.compile(r'^(greetings|hello|hi|hey|thanks|thank you|enjoy|happy|have fun|good luck|cheers|see you)\b',
                       re.I)


_NAMED = re.compile(r'[^\W_]')  # a heading's name has a letter or a digit (not "*:*" or ":" over a rule)


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _words(text):
    return len(text.split())


class Line:
    """One line of the plain text and what it is: blank, rule, heading, label, item, signature or text."""

    def __init__(self, raw):
        self.raw = raw.replace('\t', '    ').rstrip()
        self.text = self.raw.strip()
        self.indent = _indent(self.raw)
        self.kind = 'blank' if not self.text else 'text'
        self.level = 0          # a heading's level among the message's headings (0 is the highest)
        self.stars = 0          # how many asterisks wrap a starred heading
        self.underline = ''     # the character of the rule under an underlined heading
        self.number = None      # a numbered item's number
        self.marker = ''        # a numbered item's . or )
        self.body = self.text   # the words shown: a heading without its asterisks, an item without its marker

    def __repr__(self):
        return f'<{self.kind} {self.text[:40]!r}>'


def _classify(lines):
    for line in lines:
        text = line.text
        if not text:
            continue
        if _RULE.match(text):
            line.kind = 'rule'
            continue
        if _SIGNATURE.match(text):
            line.kind = 'signature'
            continue
        starred = _STARRED.match(text)
        if starred and _NAMED.search(starred.group(2)):
            inner = starred.group(2) + starred.group(4)
            line.stars = max(len(starred.group(1)), len(starred.group(3)))
            # A short line is a section's name; a long one is a sentence the writer emphasized
            line.kind = 'heading' if len(inner) <= 60 and not inner.endswith('.') else 'emphasis'
            line.body = inner
            continue
        before = _STARS_BEFORE.match(text)
        if before and len(before.group(2)) <= 60 and _NAMED.search(before.group(2)):
            line.kind, line.stars, line.body = 'heading', len(before.group(1)), before.group(2)
            continue
        wrapped = _WRAPPED.match(text)
        if wrapped and len(wrapped.group(1)) <= 60 and _NAMED.search(wrapped.group(1)):
            line.kind, line.body = 'heading', wrapped.group(1)
            continue
        dashes = _DASHES.match(line.raw)
        if dashes:
            # Each further dash a level further in, as an indent would be
            line.kind, line.body = 'bullet', dashes.group(3)
            line.indent += 2 * (len(dashes.group(2)) - 1)
            continue
        bullet = _BULLET.match(line.raw) or _TIGHT_BULLET.match(line.raw)
        if bullet:
            line.kind, line.body = 'bullet', bullet.groups()[-1]
            continue
        numbered = _NUMBERED.match(line.raw)
        if numbered:
            line.kind, line.number, line.marker, line.body = 'number', int(numbered.group(2)), numbered.group(3), \
                numbered.group(4)


def _tight_items(lines):
    """A dash and a number or a command (-100 new abilities, -/guidehelp) is an item next to other items, not
    a negative number or a wrapped line."""
    for i, line in enumerate(lines):
        match = line.kind == 'text' and _TIGHT_OTHER.match(line.raw)
        if match:
            near = [lines[k] for k in (i - 1, i + 1) if 0 <= k < len(lines)]
            if any(n.kind == 'bullet' or _TIGHT_OTHER.match(n.raw) for n in near):
                line.kind, line.body = 'bullet', match.group(2)


def _next_text(lines, i):
    """The next line after i that isn't blank, or None."""
    return next((line for line in lines[i + 1:] if line.kind != 'blank'), None)


def _underlines(lines):
    """A line with a rule straight under it is a heading ("Return of the Casino" over dashes), and so is a line
    between two rules; those rules are the heading's, not rules of their own. Starred lines next to each other are
    one emphasized notice, not headings."""
    for i, line in enumerate(lines):
        if line.kind != 'rule' or i == 0:
            continue
        title = lines[i - 1]
        above = lines[i - 2] if i >= 2 else None
        if (title.kind in ('text', 'heading', 'emphasis') and len(title.text) <= 80 and _NAMED.search(title.text)
                and (above is None or above.kind in ('blank', 'rule'))):
            title.kind, title.underline = 'heading', line.text[0]
            line.kind = 'underline'
            if above is not None and above.kind == 'rule':
                above.kind = 'underline'
    for i, line in enumerate(lines):
        if line.kind == 'heading' and line.stars and not line.underline:
            near = [lines[k] for k in (i - 1, i + 1) if 0 <= k < len(lines)]
            if any(n.stars and n.kind in ('heading', 'emphasis') for n in near):
                line.kind = 'emphasis'


def _numbers_in_sequence(lines):
    """A numbered line is an item only when it is 1 or follows the item numbered one less (two lines up at most,
    with blank lines and the items' wrapped lines between); otherwise it's a wrapped line that starts with a
    number ("increased to" / "250. Their piercing skill cap")."""
    last = None
    for line in lines:
        if line.kind == 'number':
            if line.number == 1 or (last is not None and line.number == last + 1):
                last = line.number
            else:
                line.kind, line.body = 'text', line.text
        elif line.kind in ('heading', 'rule', 'signature'):
            last = None


_SMALL_WORDS = {'a', 'an', 'and', 'of', 'the', 'for', 'to', 'in', 'on', 'or', 'with', '&', '-', '/'}


def _title_case(text):
    """Whether every word but the small ones starts with a capital, as a section's name does ("Spell Changes:",
    "Events, Missions & Tasks:") and an introducing sentence doesn't ("This patch includes:", "To do this:")."""
    words = text.rstrip(':').split()
    return bool(words) and words[0][:1].isupper() and all(
        w.lower() in _SMALL_WORDS or not w[:1].isalpha() or w[:1].isupper() for w in words)


def _has_body(lines, i):
    """Whether a heading at i would head something: a list item or a line of some length before the next heading,
    so a name closing a letter ("John Smedley") isn't one."""
    for line in lines[i + 1:]:
        if line.kind in ('heading', 'rule', 'signature'):
            return False
        if line.kind in ('bullet', 'number', 'emphasis') or len(line.text) >= 30:
            return True
    return False


def _find_headings(lines):
    """Short lines standing alone between blank lines, and short labels ending in a colon over a list."""
    for i, line in enumerate(lines):
        if line.kind != 'text':
            continue
        before = lines[i - 1] if i else None
        after = lines[i + 1] if i + 1 < len(lines) else None
        following = _next_text(lines, i)
        alone_before = before is None or before.kind in ('blank', 'rule', 'heading', 'underline')
        text = line.text
        if not alone_before or following is None or not (text[:1].isupper() or text[:1].isdigit()):
            continue
        # Not a setting, an address, a file name or a "Subject: ..." line
        if ('=' in text or re.search(r'https?:|www\.|@|:\s', text)
                or re.search(r'\.\w{2,4}$', text) or (' ' not in text and '_' in text)):
            continue
        if text.endswith(':'):
            # "Items:" over its list
            if (len(text) <= 40 and _words(text) <= 4 and _title_case(text)
                    and following.kind in ('bullet', 'number')):
                line.kind, line.body, line.level = 'label', text, 1
            continue
        if _GREETING.match(text):
            continue
        exclaims = re.search(r'[!?]["\')]*$', text)  # "Headlines!", "Dragons?"
        if len(text) > 50 or _words(text) > 7 or (_END_PUNCTUATION.search(text) and not exclaims) \
                or following.kind == 'signature' or not _has_body(lines, i):
            continue
        apart = after is None or after.kind in ('blank', 'rule', 'underline', 'bullet', 'number')
        # Straight over its text, a heading is a short name in title case ("Veeshan's Peak!" / "With this...")
        over_text = (after.kind == 'text' and _words(text) <= 6 and _title_case(text)
                     and len(after.text) > len(text) + 10)
        if (apart and (not exclaims or _words(text) <= 6)) or over_text:
            line.kind, line.body = 'heading', text


def _heading_levels(lines):
    """A heading's level follows the message's own styles: underlined with = over underlined with -, then more
    asterisks over fewer; a plain heading sits with the lowest of those, or under underlined ones. Labels sit under
    headings when the message has both."""
    def style(line):
        if line.underline:
            return (0, '=-'.find(line.underline) if line.underline in '=-' else 1)
        if line.stars:
            return (1, -line.stars)
        return None
    headings = [line for line in lines if line.kind == 'heading']
    styles = sorted({style(line) for line in headings if style(line)})
    for line in headings:
        if style(line):
            line.level = styles.index(style(line))
        elif styles:
            line.level = len(styles) if styles[-1][0] == 0 else len(styles) - 1
    for line in lines:
        if line.kind == 'label':
            line.level = (max(h.level for h in headings) + 1) if headings else 0


def _closing_signature(lines):
    """The last line, when it's a name after a dash standing apart ("- Absor", "-- Gordon", "- John Smedley,
    President and CEO"): a few words, the first a capital, ending in a letter, not an item ("- Fixed too.")."""
    text = [i for i, line in enumerate(lines) if line.kind != 'blank']
    if not text:
        return
    last = lines[text[-1]]
    previous = lines[text[-1] - 1] if text[-1] else None
    name = re.match(r'^(?:-{1,2}|~|—)\s*([A-Z][^.!?]*[A-Za-z])$', last.text)
    if (last.kind in ('bullet', 'text') and name and _words(name.group(1)) <= 8
            and (previous is None or previous.kind == 'blank')
            and not any(line.kind == 'bullet' for line in lines[:text[-1]] if line.indent == last.indent)):
        last.kind = 'signature'


def read_lines(text):
    """The plain text's lines, each with what it is."""
    lines = [Line(raw) for raw in (text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')]
    _classify(lines)
    _tight_items(lines)
    _numbers_in_sequence(lines)
    _closing_signature(lines)
    _underlines(lines)
    _find_headings(lines)
    _heading_levels(lines)
    return lines


def heading_lines(text):
    """The plain text's headings, for the list of sections and for marking them in the Plain Text tab:
    ([(line index from 0, name, level)], {indexes of the headings' lines and the rules under them})."""
    lines = read_lines(text)
    found = [(i, line.body.rstrip(':').strip(), line.level) for i, line in enumerate(lines)
             if line.kind in ('heading', 'label')]
    styled = {i for i, line in enumerate(lines) if line.kind in ('heading', 'label', 'underline')}
    return found, styled
