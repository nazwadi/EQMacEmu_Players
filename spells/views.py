import json

from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import F
from django.views.decorators.http import require_http_methods, require_safe
from django.views.decorators.vary import vary_on_cookie

from common.expansion import content_filter, expansion_view
from common.models.spells import SpellsNew
from common.models.items import Items
from spells.class_spell_eras import CLASS_SPELL_ERAS_FILE, FIELDS, rows as class_spell_era_rows
from spells.models import SpellExpansion, SpellPatchHistory
from spells.quest_rewards import quest_source
from spells.scroll_eras import scroll_eras
from spells.sources import PLAYER_SOURCES, SOURCES, spell_sources
from spells.utils import calc_buff_duration
from spells.utils import class_expansions, linked_names, prep_spell_data
from spells.vendors import SPELL_CLASSES, get_buy_list
from django.db.models import Q


@require_safe
def index(request):
    """
    Defines view for https://url.tld/spells/

    This index allows selecting spell quick list and vendor lists by class

    :param request: Http request
    :return: an Http Response object
    """
    return render(request=request,
                  template_name="spells/spells_index.html",
                  context={},
                  )


@require_safe
def export_class_spell_eras_csv(request):
    """The expansion each class got each spell in, as the CSV file the site uses (spells/data/class_spell_eras.csv)."""
    return FileResponse(open(CLASS_SPELL_ERAS_FILE, 'rb'), as_attachment=True, filename='class_spell_eras.csv',
                        content_type='text/csv; charset=utf-8')


@require_safe
def export_class_spell_eras_json(request):
    """The same rows as the CSV, as a JSON array of objects with the CSV's columns (numbers as numbers, empty as null)."""
    data = [{field: row[field] for field in FIELDS} for row in class_spell_era_rows()]
    response = HttpResponse(json.dumps(data, ensure_ascii=False, indent=1), content_type='application/json; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="class_spell_eras.json"'
    return response


@require_http_methods(["GET", "HEAD", "POST"])
def search(request):
    """
    Search for a spell by name at https://url.tld/spells/search

    :param request: Http request
    :return: Http response
    """
    classes = {
        1: "Warrior",
        2: "Cleric",
        3: "Paladin",
        4: "Ranger",
        5: "Shadowknight",
        6: "Druid",
        7: "Monk",
        8: "Bard",
        9: "Rogue",
        10: "Shaman",
        11: "Necromancer",
        12: "Wizard",
        13: "Magician",
        14: "Enchanter",
        15: "Beastlord",
    }
    if request.method in ("GET", "HEAD"):
        return render(request=request,
                      template_name="spells/search_spells.html",
                      context={"classes": classes},
                      )
    if request.method == "POST":
        spell_name = request.POST.get("spell_name", "")
        class_name = request.POST.get("class_name")
        spell_results = SpellsNew.objects.filter(name__icontains=spell_name)
        class_id = next((cid for cid, name in classes.items() if name == class_name), None)
        if class_id is not None:
            # classesN is the level the class gets the spell at; 255 means it can't use it
            spell_results = spell_results.filter(**{f"classes{class_id}__lt": 255})
        spell_results = list(spell_results)
        spell_ids = [spell.id for spell in spell_results]
        eras = scroll_eras(spell_ids)
        sources = spell_sources(spell_ids, scroll_spell_ids=set(eras))
        for spell in spell_results:
            spell.sources = [(key, *SOURCES[key]) for key in sources[spell.id]]
            spell.scroll_era = eras.get(spell.id)

        return render(request=request,
                      template_name="spells/search_spells.html",
                      context={
                          "classes": classes,
                          "spell_results": spell_results,
                      },
                      )


@require_safe
@vary_on_cookie
def list_spells(request, class_id):
    """
    Defines view for https://url.tld/spells/list/<int:pk>

    :param request: Http request
    :param class_id: a class id field unique identifier
    :return: Http response
    """
    if not 1 <= class_id <= 15:
        raise Http404("Sorry, that class id doesn't exist.")
    clsid = class_id if class_id in [2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15] else 0
    match clsid:
        case 2:
            result = (SpellsNew.objects.filter(classes2__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes2')).order_by(f"classes{clsid}"))
        case 3:
            result = (SpellsNew.objects.filter(classes3__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes3')).order_by(f"classes{clsid}"))
        case 4:
            result = (SpellsNew.objects.filter(classes4__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes4')).order_by(f"classes{clsid}"))
        case 5:
            result = (SpellsNew.objects.filter(classes5__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes5')).order_by(f"classes{clsid}"))
        case 6:
            result = (SpellsNew.objects.filter(classes6__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes6')).order_by(f"classes{clsid}"))
        case 8:
            result = (SpellsNew.objects.filter(classes8__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes8')).order_by(f"classes{clsid}"))
        case 10:
            result = (SpellsNew.objects.filter(classes10__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes10')).order_by(f"classes{clsid}"))
        case 11:
            result = (SpellsNew.objects.filter(classes11__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes11')).order_by(f"classes{clsid}"))
        case 12:
            result = (SpellsNew.objects.filter(classes12__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes12')).order_by(f"classes{clsid}"))
        case 13:
            result = (SpellsNew.objects.filter(classes13__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes13')).order_by(f"classes{clsid}"))
        case 14:
            result = (SpellsNew.objects.filter(classes14__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes14')).order_by(f"classes{clsid}"))
        case 15:
            result = (SpellsNew.objects.filter(classes15__lt=255).filter(not_player_spell=0)
                      .annotate(level=F('classes15')).order_by(f"classes{clsid}"))
        case _:
            result = None
    spells = dict()
    content = content_filter(request)
    if result is not None:
        class_spells = list(result)
        # The expansion the class could first get each spell in, in one query instead of one per spell
        expansions = class_expansions(clsid, [spell.id for spell in class_spells])
        # One query each for the items and spells that effect descriptions link to, instead of one per effect
        names = linked_names(class_spells)
        for spell in class_spells:
            expansion = expansions.get(spell.id)
            if content is not None and not (content.allows_level(spell.level) and content.allows_expansion(expansion)):
                continue
            spell_effects = prep_spell_data(spell, names)
            if spell.level in spells:
                spells[spell.level].append({"spell": spell, "spell_effects": spell_effects, "expansion": expansion})
            else:
                spells[spell.level] = [{"spell": spell, "spell_effects": spell_effects, "expansion": expansion}]
    return render(request=request,
                  template_name="spells/list.html",
                  context={"class_id": clsid,
                           "spells": spells,
                           "expansion_view": expansion_view(request)},
                  )


@require_safe
@vary_on_cookie
def buy_spells(request, class_id):
    """
    Defines view for https://url.tld/spells/buy/<int:pk>

    :param request: Http request
    :param class_id: a class id field unique identifier
    :return: Http response
    """
    if class_id not in SPELL_CLASSES:
        raise Http404("Sorry, that class id doesn't exist, or the class doesn't cast spells.")
    return render(request=request,
                  template_name="spells/buy.html",
                  context={"class_id": str(class_id),
                           "spells": get_buy_list(class_id, content_filter(request)),
                           "expansion_view": expansion_view(request)},
                  )


@require_safe
def view_spell(request, spell_id):
    """
    Defines view for https://url.tld/spells/view/<int:pk>

    :param request: Http request
    :param spell_id: a spell id field unique identifier
    :return: Http response
    """
    try:
        spell_data = SpellsNew.objects.get(pk=spell_id)
    except ObjectDoesNotExist:
        raise Http404("Sorry, that spell doesn't exist.")
    else:
        min_level = 65
        spell_min_duration = calc_buff_duration(min_level, spell_data.buff_duration_formula, spell_data.buff_duration)
        spell_min_time = spell_min_duration * 6
        spell_max_duration = calc_buff_duration(65, spell_data.buff_duration_formula, spell_data.buff_duration)
        spell_max_time = spell_max_duration * 6

        sp_effects = prep_spell_data(spell_data)

        # The items table has ~100 columns and no index on the effect columns, so these queries scan it:
        # fetch only the columns the template shows (about 4x faster than whole rows).
        items_with_effect = (Items.objects.filter(Q(click_effect=spell_data.id) |
                                                  Q(worn_effect=spell_data.id) |
                                                  Q(proc_effect=spell_data.id) |
                                                  Q(focus_effect=spell_data.id))
                             .only('id', 'Name', 'icon', 'click_effect', 'worn_effect', 'proc_effect', 'focus_effect'))

        scrolls = Items.objects.filter(scroll_effect=spell_data.id, scroll_type=7).only('id', 'Name')
        scroll_era = scroll_eras([spell_data.id], detail=True).get(spell_data.id)
        source_keys = spell_sources([spell_data.id],
                                    scroll_spell_ids={spell_data.id} if scroll_era else set())[spell_data.id]

        # Reagents: up to four (item id, count) slots, looked up in one query
        reagent_slots = [(getattr(spell_data, f'components{n}'), getattr(spell_data, f'component_counts{n}'))
                         for n in range(1, 5)]
        reagent_slots = [(item_id, count) for item_id, count in reagent_slots if item_id >= 0]
        reagents = Items.objects.only('id', 'Name').in_bulk([item_id for item_id, _ in reagent_slots])
        components = [(reagents.get(item_id), count) for item_id, count in reagent_slots]
        result = SpellExpansion.objects.filter(id=spell_id).first()
        expansion = result.expansion if result else None

        spell_patch_history = (
            SpellPatchHistory.objects
            .filter(spell_id=spell_id)
            .select_related('patch')
            .order_by('patch__patch_date')
        )

        return render(request=request,
                      template_name="spells/view_spell.html",
                      context={"spell_data": spell_data,
                               "spell_effects": sp_effects,
                               "expansion": expansion,
                               "scrolls": scrolls,
                               "spell_sources": [(key, *SOURCES[key]) for key in source_keys],
                               "scroll_era": scroll_era,
                               "quest_source": quest_source(),
                               "player_obtainable": any(key in PLAYER_SOURCES for key in source_keys),
                               "components": components,
                               "spell_min_duration": spell_min_duration,
                               "spell_min_time": spell_min_time,
                               "spell_max_duration": spell_max_duration,
                               "spell_max_time": spell_max_time,
                               "items_with_effect": items_with_effect,
                               "spell_patch_history": spell_patch_history,
                               },
                      )
