"""
Comparing two versions of a patch message side by side, with the words that differ marked.

Two messages are versions of each other when one is linked to the other (variant_of) or both are linked
to the same message. The texts are compared word by word with difflib. By default only the words count,
so text wrapped at different widths, or spaced differently, compares as the same; the reader can choose to
see line breaks and spacing differences too. Windows and Unix line endings are always treated the same.
"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import urlencode

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse

_WORD_RE = re.compile(r'\S+')
_TOKEN_RE = re.compile(r'\n|[^\S\n]+|\S+')  # line breaks, other runs of spacing, and words


@dataclass
class Segment:
    """A stretch of one version's text: the same in both, or only in this one ('only')."""
    text: str
    only: bool = False
    spacing: bool = False  # a difference in line breaks or spacing alone, shown with visible symbols


def normalize(text: str | None) -> str:
    return (text or '').replace('\r\n', '\n').replace('\r', '\n')


def _tokens(text: str, keep_spacing: bool) -> list[tuple[str, int, int]]:
    pattern = _TOKEN_RE if keep_spacing else _WORD_RE
    return [(m.group(), m.start(), m.end()) for m in pattern.finditer(text)]


def visible_spacing(text: str) -> str:
    """Spacing made visible: a dot for each space, an arrow for a tab, a return symbol before each line break."""
    return text.replace(' ', '·').replace('\t', '→').replace('\n', '↵\n')


def _segments(text: str, spans: list[tuple[int, int]], keep_spacing: bool) -> list[Segment]:
    """The text split at the character spans that are only in this version."""
    segments, last = [], 0
    for start, end in spans:
        if start > last:
            segments.append(Segment(text[last:start]))
        piece = text[start:end]
        if keep_spacing and not piece.strip():
            segments.append(Segment(visible_spacing(piece), only=True, spacing=True))
        elif keep_spacing:
            segments.append(Segment(piece.replace('\n', '↵\n'), only=True))
        else:
            segments.append(Segment(piece, only=True))
        last = end
    if last < len(text):
        segments.append(Segment(text[last:]))
    return segments


def _lines_differing(a: str, b: str) -> int:
    matcher = SequenceMatcher(None, a.split('\n'), b.split('\n'), autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in matcher.get_opcodes() if op != 'equal')


def compare_texts(a: str | None, b: str | None, keep_spacing: bool = False) -> dict:
    """
    Both texts as segments, with the parts only in each marked, and counts for the summary line.

    Words are compared whole (punctuation included), so "fixed." and "fixed" differ.
    """
    a, b = normalize(a), normalize(b)
    ta, tb = _tokens(a, keep_spacing), _tokens(b, keep_spacing)
    # autojunk off: common words such as "the" must still line up in long messages
    matcher = SequenceMatcher(None, [t[0] for t in ta], [t[0] for t in tb], autojunk=False)
    left_spans, right_spans = [], []
    passages = words_left = words_right = 0
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == 'equal':
            continue
        passages += 1
        if i2 > i1:
            left_spans.append((ta[i1][1], ta[i2 - 1][2]))
            words_left += sum(1 for t in ta[i1:i2] if t[0].strip())
        if j2 > j1:
            right_spans.append((tb[j1][1], tb[j2 - 1][2]))
            words_right += sum(1 for t in tb[j1:j2] if t[0].strip())
    return {
        'left': _segments(a, left_spans, keep_spacing),
        'right': _segments(b, right_spans, keep_spacing),
        'passages': passages,
        'words_left': words_left,
        'words_right': words_right,
        'identical': a == b,
        'same_words': [t[0] for t in _tokens(a, False)] == [t[0] for t in _tokens(b, False)],
        'lines_differing': _lines_differing(a, b) if keep_spacing else None,
    }


def _plural(n: int, word: str) -> str:
    return f'{n} {word}{"" if n == 1 else "s"}'


def summary(result: dict, keep_spacing: bool) -> str:
    """One plain sentence on how the texts differ."""
    if result['identical']:
        return 'The two texts are identical.'
    if not keep_spacing and result['same_words']:
        return 'The words are the same; the texts differ only in line wrapping or spacing.'
    counts = (f'{_plural(result["passages"], "passage")} '
              f'{"differs" if result["passages"] == 1 else "differ"}: '
              f'{_plural(result["words_left"], "word")} only in the first version, {result["words_right"]} only in the second.')
    if keep_spacing:
        n = result['lines_differing']
        return f'{_plural(n, "line")} {"differs" if n == 1 else "differ"}. {counts}'
    return counts


def version_group(message) -> int:
    """The id the message's versions share: the message they are all linked to."""
    return message.variant_of_id or message.pk


def compare_url(slug_a: str, slug_b: str, keep_spacing: bool = False) -> str:
    url = reverse('patch:compare', kwargs={'slug_a': slug_a, 'slug_b': slug_b})
    return url + ('?' + urlencode({'spacing': 'keep'}) if keep_spacing else '')


def _find(slug: str):
    """The message with this slug, or (None, its new slug) when the slug is an earlier address."""
    from .models import PatchMessage, PatchSlugRedirect

    message = PatchMessage.objects.filter(slug=slug).prefetch_related('sources').first()
    if message is not None:
        return message, None
    earlier = PatchSlugRedirect.objects.select_related('patch_message').filter(old_slug=slug).first()
    if earlier is None:
        raise Http404('No patch message has this address.')
    return None, earlier.patch_message.slug


def compare(request, slug_a: str, slug_b: str):
    """Two versions of a message side by side. 404 unless they are different versions of the same message."""
    keep_spacing = request.GET.get('spacing') == 'keep'
    a, moved_a = _find(slug_a)
    b, moved_b = _find(slug_b)
    if moved_a or moved_b:
        return redirect(compare_url(moved_a or slug_a, moved_b or slug_b, keep_spacing), permanent=True)
    if a.pk == b.pk or version_group(a) != version_group(b):
        raise Http404('These two messages are not versions of each other.')

    result = compare_texts(a.body_plaintext, b.body_plaintext, keep_spacing)
    others = [m for m in a.other_versions() if m.pk != b.pk]
    return render(request, 'patch/compare.html', {
        'left': a,
        'right': b,
        'sides': [{'n': 'first', 'label': 'First version', 'message': a, 'segments': result['left'], 'mark': 'del'},
                  {'n': 'second', 'label': 'Second version', 'message': b, 'segments': result['right'], 'mark': 'ins'}],
        'result': result,
        'summary': summary(result, keep_spacing),
        'keep_spacing': keep_spacing,
        'ignore_link': compare_url(a.slug, b.slug, False),
        'keep_link': compare_url(a.slug, b.slug, True),
        'swap_link': compare_url(b.slug, a.slug, keep_spacing),
        'others': [{'message': m, 'link': compare_url(a.slug, m.slug, keep_spacing)} for m in others],
    })
