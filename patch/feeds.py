from django.contrib.syndication.views import Feed
from django.db.models import F, Q
from django.db.models.functions import Coalesce, Greatest
from django.urls import reverse

from .models import PatchMessage
from .utils import long_date, patch_day

CHANGES_IN_FEED = 30


class LatestPatchesFeed(Feed):
    """The latest patch history: patches, hotfixes and change notices, newest first."""
    title = "EverQuest Patch Archive"
    description = "EverQuest live server patch messages, hotfixes and change notices"

    def link(self):
        return reverse('patch:index')

    def items(self):
        return PatchMessage.objects.patch_history().order_by('-patch_date', '-patch_number_this_date')[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return (item.body_plaintext or '')[:500]

    def item_pubdate(self, item):
        return item.patch_date

    def item_link(self, item):
        return reverse('patch:view', kwargs={'slug': item.slug})


def recent_changes():
    """
    The messages added to the site or whose text was corrected, as far as that was recorded (created_at or
    text_corrected_at), latest first by the later of the two, each with changed_at: that time.
    """
    return (PatchMessage.objects
            .filter(Q(created_at__isnull=False) | Q(text_corrected_at__isnull=False))
            # GREATEST is NULL if either is, so each stands in for the other when it is missing
            .annotate(changed_at=Greatest(Coalesce('created_at', 'text_corrected_at'),
                                          Coalesce('text_corrected_at', 'created_at')))
            .order_by(F('changed_at').desc(), '-id'))


class RecentChangesFeed(Feed):
    """Messages recently added to the site or with their text corrected, from both collections, latest first."""
    title = "EverQuest Patch Archive: recently added or corrected"
    description = ("Messages recently added to the archive, or whose text was corrected, latest first. Messages "
                   "added before the archive recorded when are not listed.")

    def link(self):
        return reverse('patch:index')

    def items(self):
        return recent_changes()[:CHANGES_IN_FEED]

    @staticmethod
    def corrected(item) -> bool:
        """Whether the item's latest change is a correction of its text rather than its addition."""
        return bool(item.text_corrected_at and (item.created_at is None or item.text_corrected_at > item.created_at))

    def item_title(self, item):
        return f"{'Corrected' if self.corrected(item) else 'Added'}: {item.title}"

    def item_description(self, item):
        what = f'{item.collection_label} · {item.get_patch_type_display()}, dated {long_date(patch_day(item.patch_date))}.'
        return f'{what} {(item.body_plaintext or "")[:500]}'

    def item_pubdate(self, item):
        return item.changed_at

    def item_link(self, item):
        return reverse('patch:view', kwargs={'slug': item.slug})

    def item_guid(self, item):
        # A new entry for each change: a correction is news even to a reader who saw the message added
        return f"{self.item_link(item)}#changed-{item.changed_at:%Y%m%dT%H%M%S}"

    item_guid_is_permalink = False
