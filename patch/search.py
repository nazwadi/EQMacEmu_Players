"""
Searching patch messages.

What a reader types is turned into SQL conditions:

    feign death        both words, anywhere in the message
    "feign death"      the exact phrase (line breaks and punctuation between the words don't matter)
    -death             messages without the word
    +feign             the same as feign: every plain word is required

Words long enough for the full-text index use it (MATCH ... IN BOOLEAN MODE), which is fast and gives a
relevance score. Words it can't index, those shorter than its minimum length and its stopwords ("the",
"with", ...), are matched as whole words with a regular expression instead, as are phrases and
exclusions, so every condition means exactly what it says.
"""
import re
from dataclasses import dataclass, field

from django.conf import settings

# InnoDB's defaults, which the full-text index on patch_patchmessage uses (innodb_ft_min_token_size and
# INFORMATION_SCHEMA.INNODB_FT_DEFAULT_STOPWORD). A server configured differently can set
# PATCH_SEARCH_MIN_WORD_LENGTH to match.
MIN_WORD_LENGTH = getattr(settings, 'PATCH_SEARCH_MIN_WORD_LENGTH', 3)
STOPWORDS = frozenset(
    'a about an are as at be by com de en for from how i in is it la of on or that the this to und was '
    'what when where who will with www'.split()
)

FULLTEXT_COLUMNS = 'title, body_plaintext, body_markdown'
SEARCHED_TEXT = "CONCAT_WS(' ', title, body_plaintext)"

_TOKEN_RE = re.compile(r'(?P<sign>[+-]?)(?:"(?P<phrase>[^"]*)"?|(?P<word>[^\s"]+))')
_WORD_RE = re.compile(r'[A-Za-z0-9]+')


def _words(text: str) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text)]


def _indexed(word: str) -> bool:
    """Whether the full-text index holds this word."""
    return len(word) >= MIN_WORD_LENGTH and word not in STOPWORDS


def words_pattern(words: list[str]) -> str:
    """A case-insensitive regular expression for these words in order, as whole words."""
    return r'(?i)\b' + r'[^a-z0-9]+'.join(re.escape(w) for w in words) + r'\b'


@dataclass
class ParsedQuery:
    required: list[list[str]] = field(default_factory=list)  # each entry: one word, or a phrase's words
    excluded: list[list[str]] = field(default_factory=list)

    def __bool__(self):
        return bool(self.required or self.excluded)

    @property
    def fulltext_query(self) -> str:
        """The boolean full-text query for the indexed words that must appear ('' if none)."""
        return ' '.join(f'+{w}' for words in self.required for w in words if _indexed(w))

    def sql(self) -> tuple[str, list[str]]:
        """A WHERE clause fragment (starting with AND) and its parameters."""
        clauses, params = [], []
        if self.fulltext_query:
            clauses.append(f'MATCH({FULLTEXT_COLUMNS}) AGAINST(%s IN BOOLEAN MODE)')
            params.append(self.fulltext_query)
        for words in self.required:
            # Phrases and words the index can't hold still need checking; indexed single words don't.
            if len(words) > 1 or not _indexed(words[0]):
                clauses.append(f'{SEARCHED_TEXT} REGEXP %s')
                params.append(words_pattern(words))
        for words in self.excluded:
            clauses.append(f'{SEARCHED_TEXT} NOT REGEXP %s')
            params.append(words_pattern(words))
        return ''.join(f' AND {c}' for c in clauses), params

    def relevance_sql(self) -> tuple[str, list[str]]:
        """A relevance expression and its parameters; 0 when no indexed word is required."""
        if not self.fulltext_query:
            return '0', []
        return f'MATCH({FULLTEXT_COLUMNS}) AGAINST(%s IN BOOLEAN MODE)', [self.fulltext_query]

    def highlight_patterns(self) -> list[str]:
        """Regular expressions (Python flavour) for what to highlight, longest first."""
        patterns = sorted(self.required, key=lambda words: -sum(map(len, words)))
        return [r'\b' + r'[^a-z0-9]+'.join(re.escape(w) for w in words) + r'\b' for words in patterns]


def parse_query(text: str) -> ParsedQuery:
    """Split a search into required and excluded words and phrases."""
    query = ParsedQuery()
    for m in _TOKEN_RE.finditer(text or ''):
        words = _words(m.group('phrase') if m.group('phrase') is not None else m.group('word'))
        if not words:
            continue
        # A quoted phrase, or a word with punctuation in it ("Veeshan's"), is matched as a phrase.
        (query.excluded if m.group('sign') == '-' else query.required).append(words)
    return query
