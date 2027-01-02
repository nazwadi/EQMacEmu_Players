"""The source artifact pages, at the site's top level (/artifact/), since files aren't only the patch archive's."""
from django.urls import path, re_path

from . import artifact_pages

app_name = 'artifact'
urlpatterns = [
    path('', artifact_pages.artifact_index, name='index'),
    # The address is the checksum: 64 hex digits (upper case redirects to lower); anything else is a 404
    re_path(r'^(?P<sha256>[0-9a-fA-F]{64})/$', artifact_pages.artifact_detail, name='detail'),
]
