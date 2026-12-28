"""Helpers for reading patch messages outside the patch app's own pages."""
import datetime
import re


def patch_day(patch_date: datetime.datetime) -> datetime.date:
    """
    The calendar day a patch belongs to.

    Patch dates are stored as midnight UTC, so converting them to the site's time zone (as the |date filter
    does) moves them to the evening before. Read the day in UTC instead.
    """
    return patch_date.astimezone(datetime.timezone.utc).date()


def plain_text(text: str) -> str:
    """
    A patch message's text on one line, without its typed emphasis.

    body_plaintext keeps the original messages' typed markers (** Highlights **, ### headings, - bullets),
    which read as noise in a one-line summary or excerpt.
    """
    text = re.sub(r"(?m)^\s*[-•]\s+|[*#_]{2,}|\*", " ", text or "")
    return " ".join(text.split())
