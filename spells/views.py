import json
from django.http import Http404
from django.shortcuts import render
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import F
from django.views.decorators.http import require_http_methods

from common.models.spells import SpellsNew
from common.models.items import Items
from spells.models import SpellExpansion, SpellPatchHistory
from spells.utils import calc_buff_duration
from spells.utils import linked_names, prep_spell_data
from django.db.models import Q


@require_http_methods(["GET"])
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


@require_http_methods(["GET", "POST"])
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
    if request.method == "GET":
        return render(request=request,
                      template_name="spells/search_spells.html",
                      context={"classes": classes},
                      )
    if request.method == "POST":
        spell_name = request.POST.get("spell_name")
        class_name = request.POST.get("class_name")
        level = request.POST.get("level")
        if class_name == "Warrior":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes1__lte=255))
        elif class_name == "Cleric":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes2=255))
        elif class_name == "Paladin":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes3__lte=255))
        elif class_name == "Ranger":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes4__lte=255))
        elif class_name == "Shadowknight":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes5__lte=255))
        elif class_name == "Druid":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes6__lte=255))
        elif class_name == "Monk":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes7__lte=255))
        elif class_name == "Bard":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes8__lte=255))
        elif class_name == "Rogue":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes9__lte=255))
        elif class_name == "Shaman":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes10__lte=255))
        elif class_name == "Necromancer":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes11__lte=255))
        elif class_name == "Wizard":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes12__lte=255))
        elif class_name == "Magician":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes13__lte=255))
        elif class_name == "Enchanter":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes14__lte=255))
        elif class_name == "Beastlord":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes15__lte=255))
        elif class_name == "Berserker":
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name).filter(~Q(classes16__lte=255))
        else:
            spell_results = SpellsNew.objects.filter(name__icontains=spell_name)

        return render(request=request,
                      template_name="spells/search_spells.html",
                      context={
                          "classes": classes,
                          "spell_results": spell_results,
                      },
                      )


@require_http_methods(["GET"])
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
    if result is not None:
        class_spells = list(result)
        # One query for every spell's expansion instead of one per spell.
        # SpellExpansion lives in a different database from SpellsNew, so this can't be a join.
        expansions = dict(
            SpellExpansion.objects.filter(id__in=[spell.id for spell in class_spells])
            .values_list('id', 'expansion')
        )
        # One query each for the items and spells that effect descriptions link to, instead of one per effect
        names = linked_names(class_spells)
        for spell in class_spells:
            expansion = expansions.get(spell.id)
            spell_effects = prep_spell_data(spell, names)
            if spell.level in spells:
                spells[spell.level].append({"spell": spell, "spell_effects": spell_effects, "expansion": expansion})
            else:
                spells[spell.level] = [{"spell": spell, "spell_effects": spell_effects, "expansion": expansion}]
    return render(request=request,
                  template_name="spells/list.html",
                  context={"class_id": clsid,
                           "spells": spells},
                  )


@require_http_methods(["GET"])
def buy_spells(request, class_id):
    """
    Defines view for https://url.tld/spells/buy/<int:pk>

    :param request: Http request
    :param class_id: a class id field unique identifier
    :return: Http response
    """
    clsid = str(class_id) if class_id in [2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15] else None
    filename = f'static/spell_data/spell_buy.json'
    with open(filename, 'r') as json_file:
        spell_list = json.load(json_file)
    try:
        spells = spell_list[clsid]
    except KeyError:
        raise Http404("Sorry, that class id doesn't exist, or the class doesn't cast spells.")

    for spell in spells:
        if spell['purchase_location_info'] != "None":
            grouped_locations = {}
            purchase_locations = spell['purchase_location_info'].split(';')
            for location in purchase_locations:
                merchant = location.split(',')
                zone_key = merchant[3]
                merchant_id = merchant[0].replace(' ', '')
                merchant_info = merchant[1]
                if zone_key not in grouped_locations:
                    grouped_locations.update({zone_key: []})
                grouped_locations[zone_key].append({'id': merchant_id, 'info': merchant_info})
                spell['purchase_location_info'] = grouped_locations
    return render(request=request,
                  template_name="spells/buy.html",
                  context={"class_id": clsid,
                           "spells": spells},
                  )


@require_http_methods(["GET"])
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
                                                  Q(proc_effect=spell_data.id))
                             .only('id', 'Name', 'icon', 'click_effect', 'worn_effect', 'proc_effect'))

        scrolls = Items.objects.filter(scroll_effect=spell_data.id, scroll_type=7).only('id', 'Name')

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
                               "components": components,
                               "spell_min_duration": spell_min_duration,
                               "spell_min_time": spell_min_time,
                               "spell_max_duration": spell_max_duration,
                               "spell_max_time": spell_max_time,
                               "items_with_effect": items_with_effect,
                               "spell_patch_history": spell_patch_history,
                               },
                      )
