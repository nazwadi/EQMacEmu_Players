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
from datetime import datetime, timedelta

from django.conf import settings
from django.db import connection

# InnoDB's defaults, which the full-text index on patch_patchmessage uses (innodb_ft_min_token_size and
# INFORMATION_SCHEMA.INNODB_FT_DEFAULT_STOPWORD). A server configured differently can set
# PATCH_SEARCH_MIN_WORD_LENGTH to match.
MIN_WORD_LENGTH = getattr(settings, 'PATCH_SEARCH_MIN_WORD_LENGTH', 3)
STOPWORDS = frozenset(
    'a about an are as at be by com de en for from how i in is it la of on or that the this to und was '
    'what when where who will with www'.split()
)

FULLTEXT_COLUMNS = 'title, body_plaintext'  # the message as written; its edited markdown adds formatting only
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


@dataclass
class SearchResult:
    query: ParsedQuery
    rows: list[dict]
    start_date: datetime | None  # the parsed From and To dates; None when missing or not a date
    end_date: datetime | None


def _parse_day(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, '%Y-%m-%d')
    except (TypeError, ValueError):
        return None


NO_SOURCE = 'none'  # the source filter's value for messages with no source yet
TRANSLATED = 'translated'  # and for messages whose text is a translation


def source_filter(value: str) -> str:
    """
    The source filter an address asks for: NO_SOURCE, TRANSLATED, a source's name (the messages credited to it,
    their first source), or '' for any source.
    """
    return (value or '').strip()[:100]


def search_patches(search_query='', start_date='', end_date='', tag='', sort='date', source='', copy='',
                   collection=None) -> SearchResult:
    """
    Patch messages matching a search, a date range, a tag and a source filter, as rows of their main columns.
    copy, a source's name, keeps the messages that list it as another copy (after the source they credit).
    collection, PATCH_HISTORY or CONTEXT, keeps that collection's messages; None keeps both.

    The patch notes page and its filtered exports both use this, so a download always holds what the page
    listed. Rows come newest first; oldest first when sort is 'oldest'; best match first when sort is
    'relevance' and a word was indexed. Each row has its credited source's name (source_name; None if none).
    """
    from .models import PatchMessage, PatchSource, collection_sql

    query = parse_query(search_query)
    start, end = _parse_day(start_date), _parse_day(end_date)
    if search_query.strip() and not query:
        return SearchResult(query, [], start, end)  # only punctuation was typed: nothing to search for

    where_sql, params = query.sql()
    where_sql += collection_sql(collection)
    relevance_sql, relevance_params = query.relevance_sql()
    if start:
        where_sql += ' AND patch_date >= %s'
        params.append(start)
    if end:
        # The end date includes the whole day: a message dated that evening counts.
        where_sql += ' AND patch_date < %s'
        params.append(end + timedelta(days=1))
    if tag:
        tags = PatchMessage.tags.through
        where_sql += (
            f' AND id IN (SELECT pt.{tags._meta.get_field("patchmessage").column}'
            f' FROM {tags._meta.db_table} pt JOIN {PatchMessage.tags.field.related_model._meta.db_table} t'
            f' ON t.id = pt.{tags._meta.get_field("patchtag").column} WHERE t.slug = %s)'
        )
        params.append(tag)
    sources = PatchSource._meta.db_table
    if source_filter(source) == NO_SOURCE:
        where_sql += f' AND NOT EXISTS (SELECT 1 FROM {sources} s WHERE s.patch_message_id = {PatchMessage._meta.db_table}.id)'
    elif source_filter(source) == TRANSLATED:
        # The credited source, the first in the list, is a translation.
        where_sql += (f" AND (SELECT s.translated_from FROM {sources} s WHERE s.patch_message_id ="
                      f" {PatchMessage._meta.db_table}.id ORDER BY s.position, s.id LIMIT 1) <> ''")
    elif source_filter(source):
        # Credited to this source: it is the first in the message's list.
        where_sql += (f" AND (SELECT s.name FROM {sources} s WHERE s.patch_message_id ="
                      f" {PatchMessage._meta.db_table}.id ORDER BY s.position, s.id LIMIT 1) = %s")
        params.append(source_filter(source))
    if source_filter(copy):
        where_sql += (f' AND EXISTS (SELECT 1 FROM {sources} s WHERE s.patch_message_id ='
                      f' {PatchMessage._meta.db_table}.id AND s.position > 0 AND s.name = %s)')
        params.append(source_filter(copy))
    if sort == 'relevance' and query.fulltext_query:
        order_by = 'relevance DESC, patch_date DESC, patch_number_this_date ASC'
    elif sort == 'oldest':
        order_by = 'patch_date ASC, patch_number_this_date ASC'
    else:
        order_by = 'patch_year DESC, patch_date DESC, patch_number_this_date ASC'

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT id, title, body_plaintext, patch_date, patch_year,
                   patch_number_this_date, slug, patch_type, expansion, date_basis,
                   (SELECT s.name FROM {sources} s WHERE s.patch_message_id = {PatchMessage._meta.db_table}.id
                    ORDER BY s.position, s.id LIMIT 1) AS source_name,
                   {relevance_sql} AS relevance
            FROM {PatchMessage._meta.db_table}
            WHERE 1=1{where_sql}
            ORDER BY {order_by}
            """,
            relevance_params + params,
        )
        columns = [col[0] for col in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return SearchResult(query, rows, start, end)
