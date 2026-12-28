from django import template
from django.templatetags.static import static

register = template.Library()

# Short names, also used as CSS classes (e.g. "expansion-tag kunark"). -1 means "any/default" in the
# content tables; -2 is set by the NPC search view for NPCs with no spawn data (script-spawned).
EXPANSION_NAMES = {
    -2: "script",
    -1: "default",
    0: "vanilla",
    1: "kunark",
    2: "velious",
    3: "luclin",
    4: "planes",
    5: "ykesha",
    6: "ldon",
    7: "gates",
    8: "omens",
    9: "dragons",
    10: "depths",
}

EXPANSION_ICONS = {
    0: "Original.gif",
    1: "Kunarkicon.gif",
    2: "Veliousicon.gif",
    3: "Luclinicon.gif",
    4: "Powericon.gif",
    5: "Ykeshaicon.gif",
    6: "Ldonicon.gif",
}


@register.filter(name="expansion_name")
def expansion_name(value):
    """Short name of an expansion number, or None when it isn't one."""
    return EXPANSION_NAMES.get(value)


@register.filter(name="expansion_icon_url")
def expansion_icon_url(value):
    """
    Static URL of an expansion's icon, or "" when it has none: unknown or missing (None), and the special
    values -1 (any/default), -2 (script spawn) and 99 (all remaining/default). Callers show text instead.
    """
    icon = EXPANSION_ICONS.get(value)
    return static(f"images/{icon}") if icon else ""
