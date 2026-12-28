"""
Make every patch message follow one form (S7).

Header: each message's header line as written goes in the header field. Messages from the first import
(their source notes start with OLD_IMPORT) kept it at the start of their text, inside or above dashed rules;
it moves out, so their text starts with the message itself, as the later imports' do. The later imports'
titles were their header lines, so their header is their title (without a " (2)" added for a repeated title).

Title: the header line with its date written as the day the message is stored on, "Month D, YYYY"
("1/05/99 12:30pm" becomes "January 5, 1999  12:30pm"), or just that day when there's no header line;
the importer titles new messages the same way. A title that's already taken gets " (2)", " (3)", ...

Type: a hotfix, press release or news title marks the message so, as the importer does.

Address: every message's slug is its day and its number that day, YYYY-MM-DD-N, numbered in time order.
Each slug that changes gets a redirect from the old one, so links and citations keep working. No slug
in use moves to another message; the migration stops, changing nothing, if one would.

Reversing it changes nothing: the header text and the old addresses (as redirects) are all kept.
"""
import calendar
import datetime
import re

from django.db import migrations, transaction

OLD_IMPORT = 'Combined EverQuest live server patch archive'

RULE_RE = re.compile(r'^\s*-{10,}\s*$')
MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
MONTHS['dcember'] = 12
_MONTH_PAT = '|'.join(sorted(MONTHS, key=len, reverse=True))
# The importer's header date: "April 29th, 1999", "April 14th, Noon", "May 8, 2001  3:00 am"
MONTH_DATE_RE = re.compile(
    rf'\b(?P<month>{_MONTH_PAT})\.?\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(?P<year>\d{{4}}))?',
    re.IGNORECASE)
# The beta's numeric dates: "1/05/99", "6/13/99", and once "99/2/10" (year first)
NUMERIC_DATE_RE = re.compile(r'\b(?P<a>\d{1,2})/(?P<b>\d{1,2})/(?P<c>\d{2,4})\b')
REPEAT_SUFFIX_RE = re.compile(r' \(\d+\)$')


def _numeric_day(m):
    """The date a numeric match gives, month first or (for "99/2/10") year first; None if neither fits."""
    a, b, c = int(m['a']), int(m['b']), int(m['c'])
    for year, month, day in ((c, a, b), (a, b, c)):
        year += 1900 if year < 100 else 0
        try:
            return datetime.date(year, month, day)
        except ValueError:
            continue
    return None


def find_date(line):
    """(match, the date it gives or None, whether it gives a year) for the first date in line, else None."""
    m = MONTH_DATE_RE.search(line)
    if m:
        year = int(m['year']) if m['year'] else None
        try:
            day = datetime.date(year or 2000, MONTHS[m['month'].lower()], int(m['day']))
        except ValueError:
            day = None
        return m, (day if year else None), bool(year)
    m = NUMERIC_DATE_RE.search(line)
    if m:
        return m, _numeric_day(m), True
    return None


def looks_like_header(line):
    """A short line that starts with a date, or with a few words and a date ("Server Update 6/13/99")."""
    line = line.strip()
    found = find_date(line)
    return bool(line) and len(line) <= 100 and found is not None and found[0].start() <= 15


TIME_RE = re.compile(r'\b\d{1,2}(?::\d{2})?\s*[ap]\.?m\.?|\bnoon\b|\bmidnight\b', re.IGNORECASE)


def only_a_date(line):
    """Whether a line is nothing but a date, perhaps with a time ("1/11/99 8pm")."""
    found = find_date(line.strip())
    if found is None:
        return False
    rest = TIME_RE.sub('', found[0].string[:found[0].start()] + found[0].string[found[0].end():])
    return not rest.strip(' ,.-')


def split_header(text):
    """
    (header, the text without it) for a message from the first import; ('', text) when it has none.

    A header is a line boxed between dashed rules, a dated line followed by a dashed rule or a blank line,
    or a line that is only a date and time. The rules around it go too, and the blank lines after.
    """
    lines = (text or '').splitlines(keepends=True)
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    rest = None
    if i + 2 < len(lines) and RULE_RE.match(lines[i]) and lines[i + 1].strip() and RULE_RE.match(lines[i + 2]):
        header, rest = lines[i + 1].strip(), i + 3
    elif i + 1 < len(lines) and looks_like_header(lines[i]) and (RULE_RE.match(lines[i + 1]) or not lines[i + 1].strip()):
        header, rest = lines[i].strip(), i + 2
    elif i + 1 < len(lines) and only_a_date(lines[i]):
        header, rest = lines[i].strip(), i + 1
    if rest is None:
        return '', text
    while rest < len(lines) and not lines[rest].strip():
        rest += 1
    return header, ''.join(lines[rest:])


MD_HEADING_RE = re.compile(r'^#+\s*(.*?)\s*$')


def split_markdown_header(text, header):
    """The formatted text without the header, which may be a heading there ("### April 12th, 7:00pm")."""
    md_header, body = split_header(text)
    if md_header and md_header == header:
        return body
    lines = (text or '').splitlines(keepends=True)
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and (m := MD_HEADING_RE.match(lines[i].strip())) and m.group(1) == header:
        i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        return ''.join(lines[i:])
    return None


def long_date(day):
    return f'{calendar.month_name[day.month]} {day.day}, {day.year}'


def title_for(header, day):
    """
    A title from a header line, for a message stored on day: the header with its date written as that day,
    "Month D, YYYY" ("1/05/99 12:30pm" becomes "January 5, 1999  12:30pm", "April 28th, 1999" becomes
    "April 28, 1999"). Words around the date stay as written; a comma after a date without its year becomes
    two spaces, as the archive writes "May 8, 2001  3:00 am". Just the day when there's no header line.
    """
    if not header:
        return long_date(day)
    found = find_date(header)
    if found is None:
        return f'{long_date(day)}  {header}'
    m = found[0]
    rest = header[m.end():]
    if rest.startswith(','):  # "April 14th, Noon": the comma went with the year the header left out
        rest = rest.lstrip(' ,')
        rest = f'  {rest}' if rest else ''
    return f'{header[:m.start()]}{long_date(day)}{rest}'


def patch_type_for(title, current):
    """The importer's type for a title; a plain patch title keeps the type an admin may have set."""
    if re.search(r'hot\s*fix', title, re.IGNORECASE):
        return 'hotfix'
    if re.search(r'press release', title, re.IGNORECASE):
        return 'press_release'
    if re.search(r'news bit|terrorist attack|follow.up|news story', title, re.IGNORECASE):
        return 'news'
    return current


def utc_day(patch_date):
    return patch_date.astimezone(datetime.timezone.utc).date()


def plan(messages):
    """
    The new header, text, title, type, number and slug of each message, from a list of dicts with id,
    title, slug, header, body_plaintext, body_markdown, markdown_edited, patch_date, patch_number_this_date,
    patch_type and source_notes. Returns {id: {field: new value}} with only the fields that change.
    """
    ordered = sorted(messages, key=lambda m: (m['patch_date'], m['patch_number_this_date'], m['id']))
    new = {m['id']: {} for m in messages}
    titles = {}
    for m in ordered:
        old_import = (m['source_notes'] or '').startswith(OLD_IMPORT)
        if old_import:
            header, body = split_header(m['body_plaintext'])
            if header:
                new[m['id']]['header'] = header
                new[m['id']]['body_plaintext'] = body
                if not m['markdown_edited']:
                    md_body = split_markdown_header(m['body_markdown'], header)
                    if md_body is not None:
                        new[m['id']]['body_markdown'] = md_body
            titles[m['id']] = title_for(header, utc_day(m['patch_date']))
        else:
            header = m['header'] or REPEAT_SUFFIX_RE.sub('', m['title'])
            if header != m['header']:
                new[m['id']]['header'] = header
            titles[m['id']] = title_for(header, utc_day(m['patch_date']))

    # " (2)", " (3)", ... for a title already taken, in time order
    taken = set()
    numbers = {}
    for m in ordered:
        base = title = titles[m['id']]
        n = 2
        while title.lower() in taken:
            title, n = f'{base} ({n})', n + 1
        taken.add(title.lower())
        if title != m['title']:
            new[m['id']]['title'] = title
        patch_type = patch_type_for(title, m['patch_type'])
        if patch_type != m['patch_type']:
            new[m['id']]['patch_type'] = patch_type
        day = utc_day(m['patch_date'])
        numbers[day] = numbers.get(day, 0) + 1
        if numbers[day] != m['patch_number_this_date']:
            new[m['id']]['patch_number_this_date'] = numbers[day]
        slug = f'{day:%Y-%m-%d}-{numbers[day]}'
        if slug != m['slug']:
            new[m['id']]['slug'] = slug

    # No address may change which message it shows
    current = {m['slug']: m['id'] for m in messages}
    for m in messages:
        slug = new[m['id']].get('slug')
        if slug and current.get(slug, m['id']) != m['id']:
            raise ValueError(f'{slug} would move from message {current[slug]} to message {m["id"]}')
    return {i: changes for i, changes in new.items() if changes}


FIELDS = ('id', 'title', 'slug', 'header', 'body_plaintext', 'body_markdown', 'markdown_edited', 'patch_date',
          'patch_number_this_date', 'patch_type', 'source_notes')


def apply(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSlugRedirect = apps.get_model('patch', 'PatchSlugRedirect')
    with transaction.atomic():
        messages = list(PatchMessage.objects.values(*FIELDS))
        changes = plan(messages)
        by_id = {m['id']: m for m in messages}
        redirected = set(PatchSlugRedirect.objects.values_list('old_slug', flat=True))
        # Titles and slugs are unique: clear the changing ones first, so a new value can't meet an old one.
        for i, c in changes.items():
            temporary = {f: f'__s7-{i}' for f in ('title', 'slug') if f in c}
            if temporary:
                PatchMessage.objects.filter(id=i).update(**temporary)
        for i, c in changes.items():
            PatchMessage.objects.filter(id=i).update(**c)
            old_slug = by_id[i]['slug']
            if 'slug' in c and old_slug not in redirected:
                PatchSlugRedirect.objects.create(old_slug=old_slug, patch_message_id=i)
        # A redirect whose address is now a message's own would never be used
        PatchSlugRedirect.objects.filter(old_slug__in=PatchMessage.objects.values('slug')).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0019_patchmessage_header'),
    ]

    operations = [
        migrations.RunPython(apply, migrations.RunPython.noop),
    ]
