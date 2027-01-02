"""
Source artifacts: files a reader can fetch byte for byte from a fixed public address, named by the SHA-256 of their
bytes. Two kinds only:

- a file at a pinned commit of a public GitHub repository, fetched from
  https://raw.githubusercontent.com/<owner>/<repository>/<40-hex commit>/<path>
- an Internet Archive capture as the site served it, fetched from the capture's id_ address,
  https://web.archive.org/web/<14-digit timestamp>id_/<address captured>

The archive never stores or serves the files: it records their checksum, size and address, and the message sources
each provably supports. Everything here is a pure rule on addresses and bytes, so it can be tested without a
database or a network.
"""
import gzip
import hashlib
import html
import re
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit, urlunsplit

SHA256_RE = re.compile(r'^[0-9a-f]{64}$')

GIT = 'git'
WAYBACK = 'wayback'

_RAW_GITHUB_RE = re.compile(r'^https://raw\.githubusercontent\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/([0-9a-f]{40})/(.+)$')
_BLOB_GITHUB_RE = re.compile(r'^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/blob/([^/]+)/([^?#]+)')
_WAYBACK_ID_RE = re.compile(r'^https://web\.archive\.org/web/(\d{14})id_/(https?://.+)$')
# Any Internet Archive address of a capture: a timestamp (perhaps short), any flags (id_, fw_, if_), the address
_WAYBACK_ANY_RE = re.compile(r'^https?://web\.archive\.org/web/(\d{1,14})([a-z]{2}_)?/(.+)$', re.IGNORECASE)


@dataclass(frozen=True)
class Address:
    """What a fetch address says about the file behind it."""
    kind: str
    repository: str = ''   # GIT: owner/name on GitHub
    commit: str = ''       # GIT: the 40-hex commit
    path: str = ''         # GIT: the file's path in the repository
    timestamp: str = ''    # WAYBACK: the capture's 14-digit timestamp (UTC)
    original_url: str = ''  # WAYBACK: the address captured, as the Internet Archive records it


def parse_fetch_address(url: str) -> Address:
    """
    The kind and parts of a pinned fetch address. Only the two fixed forms count: a raw.githubusercontent.com
    address at a full 40-hex commit (never a branch or tag, which move), or a web.archive.org id_ address with a
    full 14-digit timestamp (never a shortened one, which the Internet Archive resolves to whichever capture is
    nearest). Raises ValueError for anything else.
    """
    url = (url or '').strip()
    m = _RAW_GITHUB_RE.match(url)
    if m:
        owner, name, commit, path = m.groups()
        return Address(GIT, repository=f'{owner}/{name}', commit=commit, path=unquote(path))
    m = _WAYBACK_ID_RE.match(url)
    if m:
        return Address(WAYBACK, timestamp=m.group(1), original_url=m.group(2))
    raise ValueError(f'Not a pinned address (a raw.githubusercontent.com file at a 40-hex commit, or a '
                     f'web.archive.org/web/<14-digit timestamp>id_/ capture): {url!r}')


def raw_github_url(repository: str, ref: str, path: str) -> str:
    """The raw.githubusercontent.com address of a repository's file at a commit (or, for checking, a branch)."""
    return f'https://raw.githubusercontent.com/{repository}/{ref}/{path}'


def github_blob_url(repository: str, commit: str, path: str) -> str:
    """The file's page on GitHub at the pinned commit, for people (the raw address is for fetching)."""
    return f'https://github.com/{repository}/blob/{commit}/{path}'


def wayback_id_url(timestamp: str, original_url: str) -> str:
    return f'https://web.archive.org/web/{timestamp}id_/{original_url}'


def wayback_view_url(timestamp: str, original_url: str) -> str:
    """The capture in the Internet Archive's viewer, with its banner, for people."""
    return f'https://web.archive.org/web/{timestamp}/{original_url}'


def same_address(a: str, b: str) -> bool:
    """
    Whether two addresses are the same address once written the standard way (RFC 3986, section 6.2.2): the
    scheme's and host's case, and a port that is the scheme's default (:80 for http), don't count, nor does a
    fragment. Nothing else is changed: www., a trailing slash, the scheme itself (http is not https) and the
    query all count, so no two different pages are taken for one.
    """
    return bool(a and b) and _standard(a) == _standard(b)


def _standard(url: str) -> str:
    parts = urlsplit(html.unescape(url.strip()))
    scheme = parts.scheme.lower()
    host = (parts.hostname or '').lower()
    default = {'http': 80, 'https': 443}.get(scheme)
    port = f':{parts.port}' if parts.port and parts.port != default else ''
    return urlunsplit((scheme, host + port, parts.path or '/', parts.query, ''))


def wayback_capture(url: str) -> tuple[str, str] | None:
    """(timestamp, address captured) for any Internet Archive capture address, whatever its flags; else None."""
    m = _WAYBACK_ANY_RE.match((url or '').strip())
    if not m:
        return None
    original = m.group(3)
    if '://' not in original:
        original = 'http://' + original.lstrip('/')
    return m.group(1), original


# How an artifact matches a message source's address
SAME_FILE = 'file'          # the same repository file, at the pinned commit
SAME_FILE_ON_BRANCH = 'branch'  # the same repository file on a branch: it counts only if the branch has these bytes
SAME_CAPTURE = 'capture'    # the same Internet Archive capture
SAME_PAGE = 'page'          # the page captured: it counts only if the capture has the message's text


def address_match(artifact, source_url: str) -> tuple[str, str] | None:
    """
    How a message source's address names this artifact (anything with kind, repository, commit, path, timestamp
    and original_url), or None: (SAME_FILE, ''), (SAME_FILE_ON_BRANCH, the branch), (SAME_CAPTURE, '') or
    (SAME_PAGE, ''). Only exact addresses count (same_address); the two conditional kinds need the check their
    names give before they prove anything.
    """
    if not source_url:
        return None
    if artifact.kind == GIT:
        m = _BLOB_GITHUB_RE.match(source_url.strip())
        if not m:
            return None
        owner, name, ref, path = m.groups()
        if f'{owner}/{name}'.lower() != artifact.repository.lower() or unquote(path) != artifact.path:
            return None
        if ref == artifact.commit:
            return SAME_FILE, ''
        if re.fullmatch(r'[0-9a-f]{7,40}', ref):
            return None  # another commit: maybe other bytes, and this file's record names its own commit
        return SAME_FILE_ON_BRANCH, ref
    if artifact.kind == WAYBACK:
        capture = wayback_capture(source_url)
        if capture:
            timestamp, original = capture
            if timestamp == artifact.timestamp and same_address(original, artifact.original_url):
                return SAME_CAPTURE, ''
            return None  # another capture, which may hold other bytes
        if same_address(source_url, artifact.original_url):
            return SAME_PAGE, ''
    return None


# ---------------------------------------------------------------------------
# Whether a capture holds a message's text
# ---------------------------------------------------------------------------

RUN_WORDS = 6  # the text is compared in runs of this many words
_DROP_ELEMENTS = re.compile(r'<(script|style)\b.*?</\1\s*>', re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r'<[^>]*>')
_WORD = re.compile(r'[a-z0-9]+')
_CHARSET = re.compile(rb'charset\s*=\s*["\']?([A-Za-z0-9_.:-]+)', re.IGNORECASE)


def page_words(data: bytes) -> list[str]:
    """
    A saved page's words, lower case, letters and digits only: its tags, scripts and styles left out. A capture
    kept gzip-compressed (as some Internet Archive captures are served) is read decompressed; its checksum is
    still of the bytes as served.
    """
    if data[:2] == b'\x1f\x8b':
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError):
            pass
    m = _CHARSET.search(data[:4096])
    encoding = m.group(1).decode('ascii') if m else 'utf-8'
    try:
        text = data.decode(encoding, 'replace')
    except LookupError:
        text = data.decode('utf-8', 'replace')
    text = html.unescape(_TAG.sub(' ', _DROP_ELEMENTS.sub(' ', text)))
    return _WORD.findall(text.lower())


def text_words(text: str) -> list[str]:
    return _WORD.findall((text or '').lower())


def share_found(message_text: str, data: bytes) -> float:
    """
    The share of the message's text found in the page, from 0 to 1: of every run of RUN_WORDS words in the text,
    how many appear as a run in the page. Punctuation, case, line breaks and the page's markup don't count;
    a changed word loses only the runs it is in. A text shorter than one run must appear whole.
    """
    words = text_words(message_text)
    page = page_words(data)
    if not words:
        return 0.0
    if len(words) < RUN_WORDS:
        needle = ' '.join(words)
        return 1.0 if f' {needle} ' in f' {" ".join(page)} ' else 0.0
    runs = [tuple(words[i:i + RUN_WORDS]) for i in range(len(words) - RUN_WORDS + 1)]
    found = {tuple(page[i:i + RUN_WORDS]) for i in range(len(page) - RUN_WORDS + 1)}
    return sum(run in found for run in runs) / len(runs)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
