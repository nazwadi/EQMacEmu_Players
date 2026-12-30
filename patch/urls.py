from django.urls import path

from . import views
from . import trends
from . import compare
from . import corrections
from .feeds import LatestPatchesFeed

app_name = "patch"
urlpatterns = [
    path("", views.index, name="index"),
    path("topics/", views.topics, name="topics"),
    path("coverage/", views.coverage, name="coverage"),
    path("trends/", trends.trends, name="trends"),
    path("compare/<slug:slug_a>/<slug:slug_b>/", compare.compare, name="compare"),
    path("view/<slug:slug>", views.view_patch_message, name="view"),
    path("view/<slug:slug>/raw/", views.patch_raw, name="raw"),
    path("view/<slug:slug>/correction/", corrections.suggest_correction, name="correction"),
    path("export/json/", views.export_json, name="export_json"),
    path("export/csv/", views.export_csv, name="export_csv"),
    path("feed/", LatestPatchesFeed(), name="feed"),
]
