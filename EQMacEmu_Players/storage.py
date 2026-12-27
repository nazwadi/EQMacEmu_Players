from django.core.exceptions import SuspiciousFileOperation
from whitenoise.storage import CompressedManifestStaticFilesStorage


class ForgivingManifestStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """
    WhiteNoise's compressed, hashed static storage, minus two ways it can fail.

    collectstatic gives every file a content hash in its name (main.css -> main.3f9a1c2b.css) and
    {% static %} links to it, so a changed file gets a new URL and long cache lifetimes are safe.

    The stock storage refuses to deploy if any CSS or JS file references a file that doesn't exist
    (a missing source map, an old font, a mistyped image path), including files inside installed
    packages that can't be edited. And with manifest_strict, {% static %} raises for a name that isn't
    in the manifest, turning the whole page into a 500. Here, a reference that can't be resolved is
    left as it was written, which is what the non-hashed storage always did: the browser gets a 404
    for that one file instead of the deploy or the page failing.
    """
    manifest_strict = False

    def hashed_name(self, name, content=None, filename=None):
        try:
            return super().hashed_name(name, content, filename)
        except (ValueError, SuspiciousFileOperation):
            # Missing file, or a relative path that climbs out of STATIC_ROOT
            return name
