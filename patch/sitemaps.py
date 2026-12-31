"""
The sitemap of the patch archive: its fixed pages, every listing page, and every message's page and raw text, in
one file per section (/sitemap-years.xml and so on), listed in the sitemap index at /sitemap.xml.

Addresses are made from SITE_URL rather than from the Sites framework (whose default domain is example.com)
or from whichever host a request came in on, so the sitemap always names the site's canonical address, as
the message pages' citations do.
"""
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.contrib.sitemaps.views import SitemapIndexItem, x_robots_tag
from django.template.response import TemplateResponse
from django.urls import reverse

from .citation import site_url
from .listing import listed_messages, listed_sources, listed_tags, listed_years


class SiteURLSitemap(Sitemap):
    """A sitemap whose addresses start with SITE_URL."""

    def get_protocol(self, protocol=None):
        return urlsplit(settings.SITE_URL).scheme or 'https'

    def get_domain(self, site=None):
        parts = urlsplit(settings.SITE_URL)
        return (parts.netloc + parts.path).rstrip('/')


class FixedPagesSitemap(SiteURLSitemap):
    def items(self):
        return ['patch:index', 'patch:years', 'patch:topics', 'patch:coverage']

    def location(self, item):
        return reverse(item)


class YearsSitemap(SiteURLSitemap):
    def items(self):
        return [row['year'] for row in listed_years()]

    def location(self, item):
        return reverse('patch:year', kwargs={'year': item})


class TagsSitemap(SiteURLSitemap):
    def items(self):
        return [tag.slug for tag in listed_tags()]

    def location(self, item):
        return reverse('patch:topic', kwargs={'slug': item})


class SourcesSitemap(SiteURLSitemap):
    def items(self):
        return [row['key'] for row in listed_sources() if row['key']]  # the sources with a page

    def location(self, item):
        return reverse('patch:source', kwargs={'key': item})


class MessagesSitemap(SiteURLSitemap):
    """Every message, both collections, each with when it last changed if that was recorded."""

    def items(self):
        return list(listed_messages().values_list('slug', 'updated_at'))

    def location(self, item):
        return reverse('patch:view', kwargs={'slug': item[0]})

    def lastmod(self, item):
        # Only a recorded time: a message last changed before updated_at was kept has none, rather than a guess
        return item[1]


class RawMessagesSitemap(MessagesSitemap):
    def location(self, item):
        return reverse('patch:raw', kwargs={'slug': item[0]})


# Each section is a sitemap file of its own, /sitemap-<section>.xml, listed in the index at /sitemap.xml
SITEMAPS = {
    'pages': FixedPagesSitemap,
    'years': YearsSitemap,
    'tags': TagsSitemap,
    'sources': SourcesSitemap,
    'messages': MessagesSitemap,
    'raw': RawMessagesSitemap,
}


def sitemap_files():
    """The address of each section's sitemap file (and of each further page of one, ?p=2 on), absolute."""
    files = []
    for section, sitemap in SITEMAPS.items():
        sitemap = sitemap() if isinstance(sitemap, type) else sitemap
        url = site_url(reverse('sitemap-section', kwargs={'section': section}))
        files.append(url)
        files.extend(f'{url}?p={page}' for page in range(2, sitemap.paginator.num_pages + 1))
    return files


@x_robots_tag
def sitemap_index(request):
    """
    /sitemap.xml: the index of the section sitemaps. Django's own index view names the files on the host the
    request came in on (or the Sites framework's domain); this one names them from SITE_URL, as the sitemaps do.
    """
    return TemplateResponse(request, 'sitemap_index.xml',
                            {'sitemaps': [SitemapIndexItem(url) for url in sitemap_files()]},
                            content_type='application/xml')


def sitemap_urls():
    """Every address in the sitemap, absolute, in the sitemap's order."""
    urls = []
    for section in SITEMAPS.values():
        sitemap = section() if isinstance(section, type) else section
        for page in sitemap.paginator.page_range:
            urls.extend(url['location'] for url in sitemap.get_urls(page=page))
    return urls
