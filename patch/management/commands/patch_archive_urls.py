"""Print every address in the sitemap, one per line, for submitting to the Internet Archive's Save Page Now."""
from django.core.management.base import BaseCommand

from patch.sitemaps import sitemap_urls


class Command(BaseCommand):
    help = ("Print every address in the patch archive's sitemap (absolute, from SITE_URL), one per line, "
            "for submitting to the Internet Archive's Save Page Now.")

    def handle(self, *args, **options):
        for url in sitemap_urls():
            self.stdout.write(url)
