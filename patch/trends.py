"""
The trends page: how many patch messages mention a term in each year, for up to three terms.

A term is searched exactly as the patch notes page searches it (parse_query and its SQL conditions), so
quoted phrases and -word mean the same thing on both pages. Each year's count is also given as a share of
the messages the archive holds for that year, since the archive is much thinner in some years than others.

Only patch history is counted (patches, hotfixes and change notices), both the matches and each year's total, so
a share is always of the same messages its count is from.
"""
import math
from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.db import connection
from django.db.models import Count
from django.shortcuts import render
from django.urls import reverse

from .models import PATCH_HISTORY, collection_sql
from .search import ParsedQuery, parse_query

MAX_TERMS = 3
MAX_TERM_LENGTH = 100
MEASURES = ('share', 'count')

# One categorical color, line pattern and marker shape per term, in this fixed order. The colors are
# checked against the page's chart surface (#1a1a1a) for color-blind separation and 3:1 contrast; the
# dashes and shapes mean color is never the only way to tell the terms apart.
SERIES_STYLES = [
    {'color': '#338ced', 'dash': '', 'shape': 'circle', 'pattern': 'solid line, circles'},
    {'color': '#e76624', 'dash': '7 4', 'shape': 'square', 'pattern': 'dashed line, squares'},
    {'color': '#00a888', 'dash': '1.5 4', 'shape': 'triangle', 'pattern': 'dotted line, triangles'},
]

# The chart's drawing area, in SVG user units (the SVG scales to the page's width)
WIDTH, HEIGHT = 960, 340
LEFT, RIGHT, TOP, BOTTOM = 56, 150, 20, 40
RIGHT_ONE_TERM = 24  # no names at the line ends when there is only one line
LABEL_GAP = 16  # the least vertical space between two direct labels


@dataclass
class Term:
    text: str
    query: ParsedQuery
    index: int = 0
    counts: dict = field(default_factory=dict)  # year -> matching messages

    @property
    def style(self):
        return SERIES_STYLES[self.index]

    @property
    def label(self):
        """The term as typed, in quotation marks unless it already has some."""
        return self.text if '"' in self.text else f'\u201c{self.text}\u201d'

    @property
    def total(self):
        return sum(self.counts.values())


def read_terms(values: list[str]) -> tuple[list[Term], list[str]]:
    """
    The terms to chart from the address's q values, and notes on any left out: blanks and repeats are
    skipped, and only the first MAX_TERMS are kept.
    """
    terms, notes, seen = [], [], set()
    for raw in values:
        text = ' '.join((raw or '').split())
        if not text or text.lower() in seen:
            continue
        if len(text) > MAX_TERM_LENGTH:
            notes.append(f'"{text[:40]}..." is longer than {MAX_TERM_LENGTH} characters, so it was not searched.')
            continue
        query = parse_query(text)
        if not query:
            notes.append(f'"{text}" has no letters or numbers to search for.')
            continue
        if len(terms) == MAX_TERMS:
            notes.append(f'Only {MAX_TERMS} terms can be compared at once; "{text}" was left out.')
            continue
        seen.add(text.lower())
        terms.append(Term(text=text, query=query, index=len(terms)))
    return terms, notes


# The messages the page counts: the same for the matches and the totals, so the shares are right
COUNTED = PATCH_HISTORY


def year_counts(query: ParsedQuery, collection: str | None = COUNTED) -> dict[int, int]:
    """
    How many messages of the collection match the query in each year: the patch notes page's conditions, grouped
    by year.
    """
    from .models import PatchMessage

    where_sql, params = query.sql()
    where_sql += collection_sql(collection)
    with connection.cursor() as cursor:
        cursor.execute(
            f'SELECT patch_year, COUNT(*) FROM {PatchMessage._meta.db_table} WHERE 1=1{where_sql} GROUP BY patch_year',
            params,
        )
        return {year: n for year, n in cursor.fetchall()}


def archive_totals(collection: str | None = COUNTED) -> dict[int, int]:
    """How many messages of the collection the archive holds for each year."""
    from .models import PatchMessage

    return dict(PatchMessage.objects.in_collection(collection).values_list('patch_year')
                .annotate(n=Count('id')).order_by())


def share(matches: int, total: int) -> float | None:
    """matches as a percentage of total; None when the year has no messages, as there is nothing to share."""
    return 100 * matches / total if total else None


def search_link(term: str, year: int) -> str:
    """The patch notes page's search for this term, limited to one year."""
    return reverse('patch:index') + '?' + urlencode({'q': term, 'start_date': f'{year}-01-01',
                                                     'end_date': f'{year}-12-31'})


def year_link(year: int) -> str:
    """The patch notes page's list of one year's messages."""
    return reverse('patch:index') + '?' + urlencode({'start_date': f'{year}-01-01', 'end_date': f'{year}-12-31'})


def build_rows(terms: list[Term], totals: dict[int, int]) -> list[dict]:
    """
    One row per year from the archive's first year to its last, with every term's count and share. A year
    the archive has no messages for is kept (empty=True) so it can't be mistaken for a year with no matches.
    """
    if not totals:
        return []
    rows = []
    for year in range(min(totals), max(totals) + 1):
        total = totals.get(year, 0)
        cells = []
        for term in terms:
            n = term.counts.get(year, 0)
            cells.append({'term': term, 'count': n, 'share': share(n, total), 'link': search_link(term.text, year)})
        rows.append({'year': year, 'total': total, 'empty': total == 0, 'cells': cells, 'link': year_link(year)})
    return rows


def nice_ceiling(value: float, most_steps: int = 5) -> tuple[float, float]:
    """The lowest round axis maximum at or above value, and its step, with at most most_steps gridlines above 0."""
    if value <= 0:
        return 1.0, 0.25
    magnitude = 10 ** math.floor(math.log10(value / most_steps))
    for multiple in (1, 2, 2.5, 5, 10, 20):
        step = multiple * magnitude
        steps = math.ceil(value / step - 1e-9)
        if steps <= most_steps:
            return step * steps, step
    return 20 * magnitude * most_steps, 20 * magnitude  # not reached


def spread_labels(wanted: list[float], low: float, high: float, gap: float = LABEL_GAP) -> list[float]:
    """Label positions as near as possible to wanted, at least gap apart and within low..high, in input order."""
    order = sorted(range(len(wanted)), key=lambda i: wanted[i])
    placed = {}
    previous = low - gap
    for i in order:
        placed[i] = max(wanted[i], previous + gap)
        previous = placed[i]
    overflow = previous - high
    if overflow > 0:  # pushed past the bottom: move the whole stack up, keeping the gaps
        for i in order:
            placed[i] -= overflow
        floor = low
        for i in order:
            placed[i] = max(placed[i], floor)
            floor = placed[i] + gap
    return [placed[i] for i in range(len(wanted))]


def format_value(value: float, measure: str) -> str:
    if measure == 'count':
        return f'{value:g}'
    return f'{value:.1f}%' if value % 1 else f'{value:.0f}%'


def marker_path(shape: str, x: float, y: float) -> str:
    """An SVG path for a marker about 10 units across, centered on x, y."""
    if shape == 'square':
        return f'M{x - 4.5:.1f},{y - 4.5:.1f}h9v9h-9z'
    if shape == 'triangle':
        return f'M{x:.1f},{y - 6:.1f}L{x + 5.5:.1f},{y + 4:.1f}L{x - 5.5:.1f},{y + 4:.1f}z'
    return (f'M{x - 4.5:.1f},{y:.1f}a4.5,4.5 0 1,0 9,0a4.5,4.5 0 1,0 -9,0z')


def chart(terms: list[Term], rows: list[dict], measure: str) -> dict | None:
    """
    The chart's geometry: one line per term across the years, broken at years the archive has no messages
    for, with a marker for every year that has some. Plots the share of each year's messages, or the number
    of messages when measure is 'count'.
    """
    if not terms or not rows:
        return None
    right = RIGHT if len(terms) > 1 else RIGHT_ONE_TERM
    plot_w, plot_h = WIDTH - LEFT - right, HEIGHT - TOP - BOTTOM
    band = plot_w / len(rows)
    base_y = TOP + plot_h

    def value(cell):
        return cell['count'] if measure == 'count' else cell['share']

    peak = max((value(c) for row in rows if not row['empty'] for c in row['cells']), default=0)
    axis_max, step = nice_ceiling(peak or 0)
    if measure == 'count':  # whole messages only
        step = max(1, math.ceil(step))
        axis_max = max(step * math.ceil(peak / step), 4 if step == 1 else step)

    def y_of(v):
        return base_y - plot_h * v / axis_max

    ticks = []
    n_ticks = round(axis_max / step)
    for k in range(n_ticks + 1):
        v = step * k
        ticks.append({'y': round(y_of(v), 1), 'label': format_value(v, measure), 'baseline': k == 0})

    label_every = max(1, math.ceil(44 / band))
    columns, empty_bands = [], []
    for i, row in enumerate(rows):
        x = LEFT + band * (i + 0.5)
        columns.append({'year': row['year'], 'x': round(x, 1), 'left': round(LEFT + band * i, 1),
                        'width': round(band, 1), 'labelled': row['year'] % label_every == 0 or len(rows) == 1})
        if row['empty']:
            empty_bands.append({'x': round(LEFT + band * i, 1), 'width': round(band, 1), 'year': row['year']})

    series = []
    for t, term in enumerate(terms):
        segments, current, marks, last = [], [], [], None
        for i, row in enumerate(rows):
            cell = row['cells'][t]
            if row['empty']:
                if current:
                    segments.append(current)
                current = []
                continue
            x, y = columns[i]['x'], round(y_of(value(cell)), 1)
            current.append((x, y))
            last = (x, y)
            marks.append({
                'year': row['year'], 'x': x, 'y': y, 'link': cell['link'],
                'path': marker_path(term.style['shape'], x, y),
                'label': (f'{term.text}, {row["year"]}: {cell["count"]} of {row["total"]} '
                          f'message{"" if row["total"] == 1 else "s"} ({cell["share"]:.1f}%)'),
            })
        if current:
            segments.append(current)
        paths = ['M' + 'L'.join(f'{x},{y}' for x, y in seg) for seg in segments]
        series.append({'term': term, 'paths': paths, 'marks': marks, 'last': last})

    # Names at the right-hand end of each line, kept apart, with a leader line back to the line's end
    with_ends = [s for s in series if s['last']]
    label_x = LEFT + plot_w + 14
    if len(with_ends) > 1:
        placed = spread_labels([s['last'][1] for s in with_ends], TOP + 6, base_y)
        for s, y in zip(with_ends, placed):
            name = s['term'].text
            s['end_label'] = {'x': label_x, 'y': round(y, 1), 'text': name if len(name) <= 20 else name[:19] + '…',
                              'from_x': s['last'][0] + 7, 'from_y': s['last'][1]}

    return {
        'width': WIDTH, 'height': HEIGHT, 'left': LEFT, 'top': TOP, 'plot_w': round(plot_w, 1),
        'plot_h': plot_h, 'right_edge': LEFT + plot_w, 'base_y': base_y, 'year_label_y': base_y + 22,
        'ticks': ticks, 'columns': columns, 'empty_bands': empty_bands, 'series': series,
        'measure': measure,
    }


def tooltip_data(terms: list[Term], rows: list[dict]) -> dict:
    """What the hover and focus tooltip shows for each year, read by the page's script."""
    return {
        'terms': [{'text': t.text, 'color': t.style['color'], 'shape': t.style['shape']} for t in terms],
        'years': {str(row['year']): {'total': row['total'],
                                     'cells': [[c['count'], None if c['share'] is None else round(c['share'], 1)]
                                               for c in row['cells']]}
                  for row in rows},
    }


def measure_link(values: list[str], measure: str) -> str:
    return reverse('patch:trends') + '?' + urlencode([('q', v) for v in values] + [('show', measure)])


def trends(request):
    """The trends page: messages mentioning each term per year, as a chart and a table."""
    values = request.GET.getlist('q')
    measure = request.GET.get('show') if request.GET.get('show') in MEASURES else 'share'
    terms, notes = read_terms(values)
    for term in terms:
        term.counts = year_counts(term.query, COUNTED)
    totals = archive_totals(COUNTED) if terms else {}
    rows = build_rows(terms, totals)
    kept = [t.text for t in terms]
    inputs = (kept + [''] * MAX_TERMS)[:MAX_TERMS]
    return render(request, 'patch/trends.html', {
        'terms': terms,
        'notes': notes,
        'inputs': [{'n': i + 1, 'value': v} for i, v in enumerate(inputs)],
        'max_term_length': MAX_TERM_LENGTH,
        'measure': measure,
        'rows': rows,
        'chart': chart(terms, rows, measure),
        'tooltip_data': tooltip_data(terms, rows),
        'has_empty_years': any(r['empty'] for r in rows),
        'share_link': measure_link(kept, 'share'),
        'count_link': measure_link(kept, 'count'),
        'archive_total': sum(totals.values()),
        'examples': [
            {'label': '"feign death"', 'link': measure_link(['"feign death"'], 'share')},
            {'label': 'bazaar', 'link': measure_link(['bazaar'], 'share')},
            {'label': 'kunark, velious and luclin compared',
             'link': measure_link(['kunark', 'velious', 'luclin'], 'share')},
        ],
    })
