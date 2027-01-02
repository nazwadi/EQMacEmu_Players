"""
The published SHA-256 checksum of a patch message's text, and the one rule it is computed by.

A message's text is its header line and its plain text (PatchMessage.TEXT_FIELDS). The checksum is taken over
one canonical form of them, defined here and published on the message pages, so anyone holding the text can
compute the same checksum. The canonical form is made only for the checksum and for the message's .txt address;
the stored text is never changed by it.

The rule, step by step:

1. Join: the header, one line feed (U+000A), then the text. A message whose header is empty (no characters at
   all) is its text alone, with no line feed added. A missing text counts as empty.
2. Line endings: every CR LF pair, then every remaining lone CR, becomes LF.
3. Trailing space: spaces (U+0020) and tabs (U+0009) at the end of each line, and at the end of the whole text,
   are removed. No other character counts as space here.
4. Unicode: the text is put in Normalization Form C (NFC).
5. Bytes: it is encoded as UTF-8, with no byte-order mark.

Nothing else changes: no line feed is added at the end or taken away, blank lines stay, and other whitespace
(form feeds, no-break spaces, Unicode line separators) is kept as it is. The checksum is the SHA-256 of those
bytes, written as 64 lower-case hexadecimal digits, as sha256sum prints it.

Keep this module free of Django imports: it is the rule, and migrations and tests read it as it stands.
"""
import hashlib
import re
import unicodedata

_LINE_ENDINGS = re.compile(r'\r\n?')
# Spaces and tabs before each line feed, or at the very end of the text (\Z: the end, not before a final LF)
_TRAILING_SPACE = re.compile(r'[ \t]+(?=\n)|[ \t]+\Z')

# The rule in one paragraph, for the message pages and the coverage page's methods
CANONICAL_RULE = (
    'The checksum is the SHA-256 of the message\'s header, one line feed, then its text (the text alone when '
    'there is no header), with every CR LF and lone CR changed to LF, spaces and tabs at the end of each line '
    'removed, the text in Unicode Normalization Form C, encoded as UTF-8. Nothing else is changed, and the '
    'stored text is never altered to make it.')


def canonical_text(header: str | None, body: str | None) -> str:
    """The message's text in the canonical form its checksum is taken over (steps 1-4 of the rule)."""
    header, body = header or '', body or ''
    text = f'{header}\n{body}' if header else body
    text = _LINE_ENDINGS.sub('\n', text)
    text = _TRAILING_SPACE.sub('', text)
    return unicodedata.normalize('NFC', text)


def canonical_bytes(header: str | None, body: str | None) -> bytes:
    """The canonical text as the bytes that are hashed (step 5): UTF-8, no byte-order mark."""
    return canonical_text(header, body).encode('utf-8')


def message_sha256(header: str | None, body: str | None) -> str:
    """The message's published checksum: SHA-256 of its canonical bytes, as 64 lower-case hex digits."""
    return hashlib.sha256(canonical_bytes(header, body)).hexdigest()
