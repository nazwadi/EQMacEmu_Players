def navigation_context(request):
    """Add navigation context to all templates"""
    nav_section = 'database'  # default

    # Determine nav section from URL
    if 'items' in request.path or 'npcs' in request.path:
        nav_section = 'database'
    elif 'magelo' in request.path or 'transfer' in request.path:
        nav_section = 'tools'
    elif 'accounts' in request.path:
        nav_section = 'account'

    return {
        'nav_section': nav_section,
        'nav_page': request.resolver_match.url_name if request.resolver_match else None,
    }

def site_context(request):
    """
    The site's name, tagline, link-preview image and address (settings.SITE_NAME, SITE_TAGLINE, SITE_OG_IMAGE,
    SITE_URL) for every template.

    Not site_name: Django's login and logout views (the admin login among them) set site_name to the
    request's host.
    """
    from django.conf import settings
    return {'SITE_NAME': settings.SITE_NAME, 'SITE_TAGLINE': settings.SITE_TAGLINE,
            'SITE_OG_IMAGE': settings.SITE_OG_IMAGE, 'SITE_URL': settings.SITE_URL}
