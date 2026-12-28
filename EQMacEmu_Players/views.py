"""Project-wide views."""
from django.conf import settings
from django.http import HttpResponseServerError
from django.template import loader
from django.views.decorators.csrf import requires_csrf_token


@requires_csrf_token
def server_error(request, template_name='500.html'):
    """
    Django's 500 page, with the site's name.

    Like Django's own handler, this renders without the request or context processors (they may be what
    failed), so it passes in only SITE_NAME, which comes straight from settings.
    """
    template = loader.get_template(template_name)
    return HttpResponseServerError(template.render({'SITE_NAME': settings.SITE_NAME}))
