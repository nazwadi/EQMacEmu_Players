from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "zones"
urlpatterns = [
    path("", views.index, name="index"),
    path("zem", views.zem_page, name="zem"),
    path("zem/", RedirectView.as_view(pattern_name="zones:zem", permanent=True)),
    path("maps", views.maps, name="maps"),
    path("maps/", RedirectView.as_view(pattern_name="zones:maps", permanent=True)),
    # A zone's permanent addresses: its page, the page's tables as CSV, and the whole reference as JSON
    path("view/<str:short_name>.json", views.zone_json, name="json"),
    path("view/<str:short_name>/<slug:table>.csv", views.zone_table, name="table"),
    path("view/<str:short_name>/<slug:table>.json", views.zone_table_json, name="table_json"),
    path("view/<str:short_name>", views.view_zone, name="view"),
]
