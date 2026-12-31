"""Moved addresses: a 404 for a path listed in PathRedirect becomes a redirect to where the page is now."""
from django.db import DatabaseError
from django.http import HttpResponseGone, HttpResponsePermanentRedirect, HttpResponseRedirect


class PathRedirectMiddleware:
    """
    Like django.contrib.redirects' fallback middleware, without the Sites framework: only when the response is a
    404, look the request's path up in PathRedirect and answer with a 301 (permanent) or 302 to its new path, or
    410 Gone if it has none. The query string, if any, is kept unless the new path has one of its own.

    Last in MIDDLEWARE, so it sees the view's 404 before CommonMiddleware tries adding a slash.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code != 404:
            return response
        from .models import PathRedirect
        try:
            moved = PathRedirect.objects.filter(old_path=request.path).first()
        except DatabaseError:  # the table isn't there yet (migrations not run): keep the 404
            return response
        if moved is None:
            return response
        if not moved.new_path:
            return HttpResponseGone()
        location = moved.new_path
        query = request.META.get('QUERY_STRING', '')
        if query and '?' not in location:
            location = f'{location}?{query}'
        return (HttpResponsePermanentRedirect if moved.permanent else HttpResponseRedirect)(location)
