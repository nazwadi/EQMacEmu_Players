from django import template
from django.templatetags.static import static

register = template.Library()


@register.filter(name="static_format")
def static_format(value, path_pattern):
    """
    Static URL of a file whose name is built from a value, for paths {% static %} can't express:
    {{ item.icon|static_format:'images/items/item_%s.png' }} gives the same URL as
    {% static 'images/items/item_1234.png' %}, so it follows STATIC_URL and gets the hashed name.
    """
    return static(path_pattern % (value,))
