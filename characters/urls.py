from django.urls import path

from . import views
from .pop_flags_view import pop_flags_checker

app_name = "characters"
urlpatterns = [
    path("", views.index_request, name="index"),
    path("exp", views.experience, name="exp"),
    path("pop-flags", pop_flags_checker, name="pop_flags"),
    path("exp/<int:race_id>", views.experience, name="exp_race_id"),
    path("list/<str:game_account_name>", views.list_characters, name="list"),
    path("view/<str:character_name>", views.view_character, name="view"),
]
