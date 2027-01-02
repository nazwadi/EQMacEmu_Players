"""
Filters for the zone reference page (zones/templates/zones/view_zone.html): a row's eras and content flags, and
coordinates that mark themselves on the map. They build small pieces of HTML in Python because the page uses them
thousands of times.
"""
from django import template
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from zones.reference import era_sentence

register = template.Library()


def _names(names, notes):
    """Flag names, each linking to its note under "How this zone changed", TAKP's note as its hover."""
    links = []
    for n in names:
        note = (notes or {}).get(n)
        title = f' title="{escape(note)}"' if note else ''
        links.append(f'<a href="#flag-{escape(n)}" class="zone-flag"{title}>{escape(n)}</a>')
    return ' or '.join(links)


@register.filter
def flag_conditions(conditions):
    """A row's content flag conditions: 'with content flag X', 'while content flag Y is off'."""
    parts = []
    for condition in conditions or ():
        notes = condition.get('notes')
        if condition['on']:
            parts.append(f'with content flag {_names(condition["on"], notes)}')
        if condition['off']:
            parts.append(f'while content flag {_names(condition["off"], notes)} is off')
    return mark_safe('; '.join(parts))


def _era_html(era, verb):
    """A row's own limits: its eras when they narrow what it belongs to (the full sentence as the hover), and its
    content flags."""
    text = ''
    if era.get('narrows', True) and era['text']:
        text = format_html('<span class="zone-era-label" title="{}">{}</span>', era_sentence(era, verb), era['text'])
    flags = flag_conditions(era.get('conditions'))
    return mark_safe('; '.join(p for p in (text, flags) if p))


@register.filter
def era_cell(era, verb='Loads'):
    """
    An Era column's cell: the row's own eras and content flags ("Velious+", "through Kunark", "with content flag
    X"), empty when the row is there whenever the zone is (the zone's own expansion says so already). verb starts
    the label's hover sentence ("Spawns from Velious on").
    """
    if not era or not era['own']:
        return ''
    html = _era_html(era, verb)
    return format_html('<span class="zone-era">{}</span>', html) if html else ''


@register.filter
def era_note(era, verb='Loads'):
    """After a name in a list (a spawn point's NPC, an item's dropper): the eras, only when they are its own."""
    if not era or not era['own']:
        return ''
    html = _era_html(era, verb)
    return format_html(' <span class="zone-era">({})</span>', html) if html else ''


@register.filter
def loc_value(loc):
    """A /loc as the ?loc= value: 'y,x,z' (or 'y,x')."""
    return ','.join(str(c) for c in loc if c is not None)


@register.filter
def loc_link(loc):
    """A /loc (y, x, z) as a link that marks it on the map; its address is the page's permanent ?loc= form."""
    if not loc:
        return ''
    value = loc_value(loc)
    text = ', '.join(str(c) for c in loc if c is not None)
    return format_html('<a class="zone-loc" href="?loc={}#map" data-loc="{}">{}</a>', value, value, text)


@register.filter
def loc_text(loc):
    """A /loc (y, x, z) as it is written: 'y, x, z'."""
    return ', '.join(str(c) for c in loc if c is not None) if loc else ''
