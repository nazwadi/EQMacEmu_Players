"""
URL configuration for EQMacEmu Accounts project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from django_otp.admin import OTPAdminSite
from django_otp_webauthn.views import BeginCredentialRegistrationView, CompleteCredentialRegistrationView
from accounts.webauthn_views import MfaWebAuthnBeginView, MfaWebAuthnCompleteView
from django.views.i18n import JavaScriptCatalog

admin.site.__class__ = OTPAdminSite
from django.shortcuts import redirect
from accounts import views as accounts_views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from quests.views import NPCLookupView
from django.http import HttpResponse
from django.contrib.sitemaps.views import sitemap
from django.urls import reverse
from patch.sitemaps import SITEMAPS, sitemap_index

admin.site.site_header = "EQMacEmu Accounts Administration"

def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        # Add any directories you want to disallow:
        # "Disallow: /admin/",
        # "Disallow: /api/",
        # The sitemap's address is the site's own (SITE_URL), as are the addresses it lists
        f"Sitemap: {settings.SITE_URL.rstrip('/')}{reverse('sitemap')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")

urlpatterns = [
    path("", accounts_views.index_request, name="home"),
    path("__debug__/", include("debug_toolbar.urls")),
    path("accounts/", include("accounts.urls")),
    path(settings.ADMIN_URL, admin.site.urls),  # Use the custom admin URL
    path('npc-lookup/', NPCLookupView.as_view(), name='npc_lookup'),
    path("characters/", include("characters.urls")),
    path("character_transfer/", include("character_transfer.urls")),
    path("common/", include("common.urls")),
    path("dkp/", include("dkp.urls")),
    path("factions/", include("factions.urls")),
    path("items/", include("items.urls")),
    path("magelo/", include("magelo.urls")),
    path("npcs/", include("npcs.urls")),
    path("patch/", include("patch.urls")),
    # Source files by checksum: /artifact/ and /artifact/<sha256>/ (patch/artifact_pages.py)
    path("artifact/", include("patch.artifact_urls")),
    path("pets/", include("pets.urls")),
    path("quests/", include("quests.urls")),
    path("recipes/", include("recipes.urls")),
    path("spells/", include("spells.urls")),
    path("zones/", include("zones.urls")),
    path("mdeditor/", include('mdeditor.urls')),
    # WebAuthn API — registration uses stock views; authentication uses our
    # custom views that understand the pending-MFA session.
    path("accounts/webauthn/registration/begin/", BeginCredentialRegistrationView.as_view(), name="webauthn-register-begin"),
    path("accounts/webauthn/registration/complete/", CompleteCredentialRegistrationView.as_view(), name="webauthn-register-complete"),
    path("accounts/webauthn/authentication/begin/", MfaWebAuthnBeginView.as_view(), name="webauthn-auth-begin"),
    path("accounts/webauthn/authentication/complete/", MfaWebAuthnCompleteView.as_view(), name="webauthn-auth-complete"),
    path("accounts/webauthn/jsi18n/", JavaScriptCatalog.as_view(packages=["django_otp_webauthn"]), name="webauthn-js-i18n"),
    path("raids/", include("raid_scheduler.urls")),
    path("petitions/", include("petitions.urls")),
    path('robots.txt', robots_txt),
    # The sitemap index, and a sitemap file for each of its sections (sitemap-messages.xml and so on)
    path('sitemap.xml', sitemap_index, name='sitemap'),
    path('sitemap-<slug:section>.xml', sitemap, {'sitemaps': SITEMAPS}, name='sitemap-section'),
    # Old AllaClone links (/allaclone/item.php?id=..., etc.): this site replaces it, so send them to the home page
    re_path(r"^allaclone(?:/.*)?$", RedirectView.as_view(pattern_name="home", permanent=True), name="allaclone_redirect"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.WIKI_REDIRECT_URL:
    # /wiki/... (MediaWiki article URLs) and /w/... (MediaWiki script, API and image URLs)
    # go to the configured wiki's front page.
    # RedirectView %-formats its url, so escape any % in it (e.g. %20).
    urlpatterns.append(re_path(
        r"^(?:wiki|w)(?:/.*)?$",
        RedirectView.as_view(url=settings.WIKI_REDIRECT_URL.replace('%', '%%'), permanent=True),
        name="wiki_redirect",
    ))

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += staticfiles_urlpatterns()

handler500 = 'EQMacEmu_Players.views.server_error'
