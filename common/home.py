"""
Data for the archive homepage: collection sizes, this week's patch history and patch notes per year.

The patch figures are of patch history only (patches, hotfixes and change notices), not the context kept with it
(news, press releases and developer posts).
"""
import datetime
import math

from django.db.models import Count, Max, Min
from django.template.defaultfilters import truncatewords
from django.urls import reverse

from common.models.faction import FactionList
from common.models.items import Items
from common.models.npcs import NPCTypes
from common.models.spells import SpellsNew
from common.models.tradeskill import TradeskillRecipe
from common.models.zones import Zone
from patch.models import PatchMessage
from patch.utils import patch_day, plain_text
from quests.models import Quests

# Example searches under the homepage search box: an NPC, an item, a zone, a spell and an expansion (for patch notes)
SEARCH_EXAMPLES = ["Lady Vox", "Cloak of Flames", "Plane of Fear", "Spirit of Wolf", "Luclin"]

# How far either side of today a patch can fall and still count as "this week" in history
HISTORY_WINDOW_DAYS = 3
# The history list shows at least this many patches, topping up from outside the week when it's quiet...
HISTORY_MIN_ENTRIES = 3
# ...and at most this many, nearest to today's date first
HISTORY_MAX_ENTRIES = 6

# The patch notes chart labels every year up to this many years, and only every fifth year (2000, 2005, ...) beyond
CHART_LABEL_EVERY_YEAR_UP_TO = 12


def collections(patch_years: dict) -> list:
    """
    One entry per archive collection, in display order, with its size and a link.

    Quests only counts published quests, because drafts are hidden from everyone but staff;
    the tile is dropped while there are none.
    """
    first, last = patch_years.get('patch_year__min'), patch_years.get('patch_year__max')
    patch_span = f"{first}–{last}" if first and last and first != last else f"{first or ''}"
    entries = [
        {
            # The patch archive; its figure is patch history, as the blurb says
            "name": "Patch Archive", "icon": "fa-scroll", "url": reverse("patch:index"),
            "count": PatchMessage.objects.patch_history().count(),
            "blurb": f"Official patch messages, hotfixes and change notices, {patch_span}.",
        },
        {
            "name": "Items", "icon": "fa-shield-alt", "url": reverse("items:search"),
            "count": Items.objects.count(),
            "blurb": "Stats, effects, drops, merchants and tradeskill uses.",
        },
        {
            "name": "NPCs", "icon": "fa-dragon", "url": reverse("npcs:index"),
            "count": NPCTypes.objects.count(),
            "blurb": "Spawn points, loot, factions and spells.",
        },
        {
            "name": "Spells", "icon": "fa-hat-wizard", "url": reverse("spells:index"),
            "count": SpellsNew.objects.count(),
            "blurb": "Effects, class levels and where each spell comes from.",
        },
        {
            "name": "Zones", "icon": "fa-map", "url": reverse("zones:index"),
            "count": Zone.objects.count(),
            "blurb": "NPCs, items, ground spawns and experience modifiers.",
        },
        {
            "name": "Quests", "icon": "fa-book-open", "url": reverse("quests:index"),
            "count": Quests.objects.filter(status="published").count(),
            "blurb": "Quest steps, rewards and faction.",
        },
        {
            "name": "Recipes", "icon": "fa-hammer", "url": reverse("recipes:index"),
            "count": TradeskillRecipe.objects.count(),
            "blurb": "Components, containers and trivials for every tradeskill.",
        },
        {
            "name": "Factions", "icon": "fa-flag", "url": reverse("factions:index"),
            "count": FactionList.objects.count(),
            "blurb": "Who raises and lowers each faction.",
        },
    ]
    return [entry for entry in entries if entry["count"]]


def _summary(text: str) -> str:
    """The opening words of a patch message for the history list."""
    return truncatewords(plain_text(text), 20)


def _days_apart(a: datetime.date, b: datetime.date) -> int:
    """Days between two dates' month and day, ignoring the year and wrapping around New Year."""
    day_a = datetime.date(2000, a.month, a.day).timetuple().tm_yday  # 2000 is a leap year, so Feb 29 has a slot
    day_b = datetime.date(2000, b.month, b.day).timetuple().tm_yday
    gap = abs(day_a - day_b)
    return min(gap, 366 - gap)


def this_week_in_history(today: datetime.date) -> tuple:
    """
    Patches released near today's date in earlier years, oldest year first.

    Takes the patches nearest to today's month and day, up to HISTORY_MAX_ENTRIES of those within
    HISTORY_WINDOW_DAYS. When fewer than HISTORY_MIN_ENTRIES fall inside the window, the next nearest
    patches top the list up.

    :return: (patches, within_window) where each patch is a dict for the template, and within_window says
             whether every patch shown falls inside the window.
    """
    patches = []
    for patch in PatchMessage.objects.patch_history().only("title", "slug", "patch_date", "patch_type", "body_plaintext"):
        day = patch_day(patch.patch_date)
        patches.append((_days_apart(day, today), day, patch))
    patches.sort(key=lambda entry: (entry[0], entry[1]))

    in_window = [entry for entry in patches if entry[0] <= HISTORY_WINDOW_DAYS][:HISTORY_MAX_ENTRIES]
    within_window = len(in_window) >= HISTORY_MIN_ENTRIES
    shown = in_window if within_window else patches[:HISTORY_MIN_ENTRIES]

    shown.sort(key=lambda entry: entry[1])
    return [
        {
            "title": patch.title,
            "url": patch.get_absolute_url(),
            "day": day,
            "patch_type": patch.get_patch_type_display(),
            "summary": _summary(patch.body_plaintext),
        }
        for _, day, patch in shown
    ], within_window


def patch_notes_by_year() -> dict:
    """
    Patch note counts per year, oldest first, for the homepage column chart.

    The axis runs from 0 to the busiest year rounded up to a multiple of 10, with a tick at the halfway point;
    each year's "percent" is its bar height on that axis.
    """
    years = list(PatchMessage.objects.patch_history().values("patch_year").annotate(count=Count("id"))
                 .order_by("patch_year"))
    busiest = max((year["count"] for year in years), default=0)
    axis_max = math.ceil(busiest / 10) * 10 if busiest else 0
    for year in years:
        year["percent"] = round(year["count"] * 100 / axis_max) if axis_max else 0
        year["is_busiest"] = year["count"] == busiest
        year["labelled"] = len(years) <= CHART_LABEL_EVERY_YEAR_UP_TO or year["patch_year"] % 5 == 0
    # Each tick's distance from the top of the plot, as a percentage, so the label can sit on its gridline
    ticks = [{"value": axis_max, "top": 0}, {"value": axis_max // 2, "top": 50}, {"value": 0, "top": 100}] if axis_max else []
    return {"years": years, "ticks": ticks}


def homepage_context(today: datetime.date) -> dict:
    """Everything the homepage template needs."""
    patch_years = PatchMessage.objects.patch_history().aggregate(Min("patch_year"), Max("patch_year"))
    history, history_in_window = this_week_in_history(today)
    return {
        "search_examples": SEARCH_EXAMPLES,
        "collections": collections(patch_years),
        "history": history,
        "history_in_window": history_in_window,
        "patch_years": patch_notes_by_year(),
        "first_patch_year": patch_years["patch_year__min"],
        "last_patch_year": patch_years["patch_year__max"],
    }
