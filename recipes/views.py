from django.shortcuts import render, redirect
from django.db import connections
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist
from django.views.decorators.http import require_safe, require_http_methods

from common.models.tradeskill import TradeskillRecipe
from common.models.tradeskill import TradeskillRecipeEntries


@require_safe
def index(request):
    """
    Placeholder
    :param request:
    :return:
    """
    if request.method in ("GET", "HEAD"):
        return render(request=request,
                      template_name="recipes/search_recipe.html")


@require_http_methods(["GET", "HEAD", "POST"])
def search(request):
    """
    Search for a recipe by name

    :param request: Http request
    :return: Http response
    """
    tradeskill_options = {
        59: "Alchemy",
        60: "Baking",
        63: "Blacksmithing",
        65: "Brewing",
        55: "Fishing",
        64: "Fletching",
        68: "Jewelry Making",
        56: "Make Poison",
        69: "Pottery",
        58: "Research",
        57: "Tinkering",
        61: "Tailoring",
        75: "Quest Combine",
    }
    if request.method in ("GET", "HEAD"):
        return render(request=request,
                      template_name="recipes/search_recipe.html",
                      context={
                          "tradeskill_options": tradeskill_options,
                      })

    if request.method == "POST":
        recipe_name = request.POST.get("recipe_name", "")
        tradeskill = request.POST.get("tradeskill", "-1")
        min_trivial = request.POST.get("min_trivial", "0")
        max_trivial = request.POST.get("max_trivial", "300")
        query_limit = request.POST.get("query_limit", "50")
        try:
            query_limit = int(query_limit)
        except ValueError:
            return redirect("/recipes/search")
        if query_limit < 0:
            query_limit = 0
        elif query_limit > 200:  # yes, this is an arbitrary limit on search results
            query_limit = 200
        if tradeskill == "-1":  # any tradeskill
            results = (TradeskillRecipe.objects.filter(name__icontains=recipe_name)
                       .filter(trivial__gte=min_trivial).filter(trivial__lte=max_trivial)[:query_limit])
        else:
            results = (TradeskillRecipe.objects.filter(name__icontains=recipe_name).filter(tradeskill=tradeskill)
                       .filter(trivial__gte=min_trivial).filter(trivial__lte=max_trivial)[:query_limit])

        search_results = list()
        for result in results:
            recipe_entries = TradeskillRecipeEntries.objects.filter(recipe_id=result.id).order_by("-success_count")
            search_results.append((result, recipe_entries))

        return render(request=request,
                      context={
                          "tradeskill_options": tradeskill_options,
                          "search_results": search_results
                      },
                      template_name="recipes/search_recipe.html")


def view_recipe(request, recipe_id):
    """
    Defines view for https://url.tld/recipes/view/<int:pk>

    :param request: Http request
    :param recipe_id: a tradeskill_recipes id field unique identifier
    :return: Http response
    """
    try:
        tradeskill_recipe = TradeskillRecipe.objects.get(id=recipe_id)
    except ObjectDoesNotExist:
        messages.error(request, f"Recipe ID {recipe_id} does not exist. Try again.")
        return redirect("/recipes/search")
    tradeskill_recipe_entries = TradeskillRecipeEntries.objects.filter(recipe_id=recipe_id).order_by("-component_count")
    cursor = connections['game_database'].cursor()
    cursor.execute("""SELECT item_id
                      FROM tradeskill_recipe_entries
                      WHERE recipe_id=%s AND iscontainer='1';""", [tradeskill_recipe.id])
    tradeskill_containers = cursor.fetchall()
    return render(request=request,
                  context={
                      "tradeskill_recipe": tradeskill_recipe,
                      "tradeskill_recipe_entries": tradeskill_recipe_entries,
                      "tradeskill_containers": tradeskill_containers
                  },
                  template_name="recipes/view_recipe.html")
