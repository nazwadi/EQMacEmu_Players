from django.urls import path

from . import views
from . import trends
from . import compare
from . import corrections
from . import listing
from .feeds import LatestPatchesFeed, RecentChangesFeed

app_name = "patch"
urlpatterns = [
    path("", views.index, name="index"),
    path("topics/", views.topics, name="topics"),
    path("coverage/", views.coverage, name="coverage"),
    path("trends/", trends.trends, name="trends"),
    path("compare/<slug:slug_a>/<slug:slug_b>/", compare.compare, name="compare"),
    path("view/<slug:slug>", views.view_patch_message, name="view"),
    # The message's canonical text, exactly the bytes its published SHA-256 is taken over
    path("view/<slug:slug>.txt", views.patch_text, name="text"),
    # The message's address with a slash added, as links and pastes often have it, goes to the address
    path("view/<slug:slug>/", views.view_with_slash, name="view_with_slash"),
    path("view/<slug:slug>/raw/", views.patch_raw, name="raw"),
    path("view/<slug:slug>/correction/", corrections.suggest_correction, name="correction"),
    path("export/json/", views.export_json, name="export_json"),
    path("export/csv/", views.export_csv, name="export_csv"),
    path("feed/", LatestPatchesFeed(), name="feed"),
    path("feed/changes/", RecentChangesFeed(), name="feed_changes"),
    # Listing pages at fixed addresses, for crawlers and archives
    path("year/", listing.years, name="years"),
    path("year/<int:year>/", listing.year, name="year"),
    path("topic/", listing.topic_root, name="topic_root"),
    path("topic/<slug:slug>/", listing.topic, name="topic"),
    # The topic pages' first addresses, before 0079: they redirect for good
    path("tag/", listing.tag_root, name="tag_root"),
    path("tag/<slug:slug>/", listing.tag_moved, name="tag_moved"),
    path("source/", listing.source_root, name="source_root"),
    path("source/<slug:key>/", listing.source, name="source"),
]
