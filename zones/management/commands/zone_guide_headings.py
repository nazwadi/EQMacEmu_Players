"""
List the headings written inside the zone guide's text (<h1> to <h6>), zone by
zone and section by section, so editors can move each such part into its own section by hand. Reads only; changes
nothing.

    python manage.py zone_guide_headings                 # Markdown to the screen
    python manage.py zone_guide_headings --output report.md
"""
import datetime
import re
from html import unescape

from django.core.management.base import BaseCommand
from django.db import connection

from zones.models import GUIDE_PLACEMENTS, ZoneGuide

HEADING = re.compile(r'<h([1-6])\b[^>]*>(.*?)</h\1\s*>', re.I | re.S)
TAG = re.compile(r'<[^>]+>')


def headings(html):
    """[(level, text)] of the HTML's heading elements, in order."""
    found = []
    for level, inner in HEADING.findall(html or ''):
        text = re.sub(r'\s+', ' ', unescape(TAG.sub('', inner))).strip()
        found.append((int(level), text or '(empty heading)'))
    return found


class Command(BaseCommand):
    help = 'List the headings inside the zone guide\'s text, for moving parts into their own sections by hand.'

    def add_arguments(self, parser):
        parser.add_argument('--output', help='Write the report to this file instead of the screen')

    def handle(self, *args, **options):
        lines = ['# Headings inside the zone guide\'s text', '',
                 'Each zone\'s sections, in page order, with the headings written inside their text (HTML h1-h6). '
                 'A heading inside a section usually starts a part that could be a section of its own: cut and '
                 'paste it into a new section (text unchanged) under the right standard heading. Read-only report '
                 'from `manage.py zone_guide_headings`; nothing was changed.', '']
        total = zones = 0
        placements = {p: i for i, (p, _) in enumerate(GUIDE_PLACEMENTS)}
        for guide in ZoneGuide.objects.prefetch_related('sections').order_by('short_name'):
            parts = []
            for section in sorted(guide.sections.all(), key=lambda s: (placements.get(s.placement, 99), s.order,
                                                                         s.id)):
                found = headings(section.body)
                if not found:
                    continue
                label = section.get_placement_display() + (f' › {section.heading}' if section.heading else '')
                parts.append(f'- **{label}** (`#{section.anchor}`, from `{section.migrated_from or "the admin"}`):')
                for level, text in found:
                    parts.append(f'  - h{level}: {text}')
                total += len(found)
            if parts:
                zones += 1
                lines += [f'## {guide.short_name}', ''] + parts + ['']
        database = connection.settings_dict['NAME']
        lines.insert(4, f'{total} headings in {zones} zones. Database: {database}, read {datetime.date.today()}.')
        lines.insert(5, '')
        report = '\n'.join(lines) + '\n'
        if options['output']:
            with open(options['output'], 'w', encoding='utf-8') as handle:
                handle.write(report)
            self.stdout.write(f'Wrote {options["output"]}: {total} headings in {zones} zones.')
        else:
            self.stdout.write(report)
