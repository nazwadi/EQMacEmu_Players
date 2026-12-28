from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()

# A zone's map is a base file plus up to three optional layer files
_MAP_FILE_SUFFIXES = ("", "_1", "_2", "_3")


@register.filter(name="static_format")
def static_format(value, path_pattern):
    """
    Static URL of a file whose name is built from a value, for paths {% static %} can't express:
    {{ item.icon|static_format:'images/items/item_%s.png' }} gives the same URL as
    {% static 'images/items/item_1234.png' %}, so it follows STATIC_URL and gets the hashed name.
    """
    return static(path_pattern % (value,))


@register.filter(name="zone_map_urls")
def zone_map_urls(short_name):
    """
    Static URLs of the map files a zone has (assets/maps/<short_name>.txt and its _1 to _3 layers), for the
    map scripts. Listing only files that exist saves the browser a 404 per missing layer, and the URLs carry
    the hashed names so an edited map reaches visitors who have the old one cached.
    """
    paths = [f"assets/maps/{short_name}{suffix}.txt" for suffix in _MAP_FILE_SUFFIXES]
    return [static(path) for path in paths if finders.find(path)]
