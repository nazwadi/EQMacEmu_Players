import datetime
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from django.utils.functional import cached_property
from django.urls import reverse
from mdeditor.fields import MDTextField
from django.template.defaultfilters import truncatewords

from django.contrib.auth.models import User

from .artifacts import GIT, WAYBACK, github_blob_url, same_address, wayback_view_url
from .text_hash import canonical_text, message_sha256
from .utils import patch_day, source_key

PATCH_TYPE_CHOICES = [
    ('patch', 'Patch'),
    ('hotfix', 'Hotfix'),
    ('change_notice', 'Change notice'),
    ('press_release', 'Press Release'),
    ('news', 'News'),
    ('developer_post', 'Developer post'),
]
PATCH_TYPE_LABELS = dict(PATCH_TYPE_CHOICES)
# Each type in the words people search with, for page titles and descriptions ("patch notes", not "patch message")
SEARCH_LABELS = {'patch': 'Patch Notes', 'hotfix': 'Hotfix Notes', 'change_notice': 'Change Notice',
                 'press_release': 'Press Release', 'news': 'News', 'developer_post': 'Developer Post'}

# The archive's two collections, read from a message's type. Patch history: official statements of what changed
# in the game or client. Context: what was said around them. The stored types never change for this; a message's
# collection is always worked out from its type.
PATCH_HISTORY = 'patch_history'
CONTEXT = 'context'
COLLECTION_CHOICES = [(PATCH_HISTORY, 'Patch history'), (CONTEXT, 'Context')]
COLLECTION_LABELS = dict(COLLECTION_CHOICES)
PATCH_HISTORY_TYPES = ('patch', 'hotfix', 'change_notice')
CONTEXT_TYPES = ('developer_post', 'news', 'press_release')
COLLECTION_TYPES = {PATCH_HISTORY: PATCH_HISTORY_TYPES, CONTEXT: CONTEXT_TYPES}
# The types as lists for raw SQL, as in "patch_type IN ({PATCH_HISTORY_TYPES_SQL})". Made from the fixed type
# names above, never from input, so they are safe to put in a query's text.
PATCH_HISTORY_TYPES_SQL = ', '.join(f"'{t}'" for t in PATCH_HISTORY_TYPES)
CONTEXT_TYPES_SQL = ', '.join(f"'{t}'" for t in CONTEXT_TYPES)
# For a foreign key to the messages that may only name patch history, such as an item's patch history
PATCH_HISTORY_ONLY = {'patch_type__in': PATCH_HISTORY_TYPES}

# The rule for the two collections, in one line, for the pages and the admin
COLLECTION_RULE = ('A change notice is an official statement that a change to the game or client was made, or goes '
                   'live on a stated date, whoever posted it, outside a patch message. Promises or plans ("will '
                   'change next patch") are context. A developer post is developer commentary (forum post, Q&A, '
                   'letter) that doesn\'t itself state a change.')

# A message's text: a change to any of these on a saved message records the time in text_corrected_at.
# body_markdown, a retired copy the site doesn't show, edit or export, isn't the text
TEXT_FIELDS = ('header', 'body_plaintext')


def collection_of(patch_type: str) -> str:
    """The collection of a type: PATCH_HISTORY, or CONTEXT for the context types (and any unknown one)."""
    return PATCH_HISTORY if patch_type in PATCH_HISTORY_TYPES else CONTEXT


def collection_sql(collection: str | None, column: str = 'patch_type') -> str:
    """
    A WHERE fragment, starting with AND, limiting a raw query to one collection (PATCH_HISTORY or CONTEXT); ''
    for both (None). column is the type column as the query names it, such as 'm.patch_type'.
    """
    if collection is None:
        return ''
    types = {PATCH_HISTORY: PATCH_HISTORY_TYPES_SQL, CONTEXT: CONTEXT_TYPES_SQL}[collection]
    return f' AND {column} IN ({types})'


def mark_text_corrected(messages, when=None) -> int:
    """
    For a data migration that corrects messages' text: record the correction on these messages, a queryset of
    the migration's own historical PatchMessage, by setting text_corrected_at and updated_at to when (now if not
    given), and bring their published checksums (text_sha256) in step with the corrected text. Returns how many
    were marked. Call it after the text is changed.

    PatchMessage.save() records a correction itself, but a migration's historical model doesn't run the model's
    own save(), and queryset.update() runs neither it nor auto_now. So a migration that changes header
    or body_plaintext on messages already on the site calls this on the messages it changed.
    """
    when = when or timezone.now()
    count = messages.update(text_corrected_at=when, updated_at=when)
    refresh_text_sha256(messages)
    return count


def refresh_text_sha256(messages) -> int:
    """
    Set text_sha256 from the stored text on these messages (a queryset, of the model or a migration's historical
    model), where it differs. For a data migration that adds messages or changes their text: queryset.update()
    and a historical model's save() don't compute it. Returns how many changed. A model from before the checksum
    existed (a migration before 0090) has nothing to set.
    """
    model = getattr(messages, 'model', None)
    if model is None or not any(f.name == 'text_sha256' for f in model._meta.concrete_fields):
        return 0
    changed = 0
    for pk, header, body, current in messages.values_list('pk', 'header', 'body_plaintext', 'text_sha256'):
        checksum = message_sha256(header, body)
        if checksum != current:
            model._base_manager.filter(pk=pk).update(text_sha256=checksum)
            changed += 1
    return changed


class PatchMessageQuerySet(models.QuerySet):
    def patch_history(self):
        """Patches, hotfixes and change notices."""
        return self.filter(patch_type__in=PATCH_HISTORY_TYPES)

    def context(self):
        """News, press releases and developer posts."""
        return self.filter(patch_type__in=CONTEXT_TYPES)

    def in_collection(self, collection: str | None):
        """The messages of one collection (PATCH_HISTORY or CONTEXT), or every message for None."""
        if collection is None:
            return self.all()
        return self.filter(patch_type__in=COLLECTION_TYPES[collection])

# The beta's phases, as the beta messages give them: (first day, last day, phase, the words that show it). A beta
# message dated between two ranges (September 8, 1998, in the week Phase 2 began) has no phase shown.
BETA_PHASES = [
    (datetime.date(1998, 1, 1), datetime.date(1998, 9, 6), 'before Phase 2',
     'The September 4, 1998 message: a player wipe "in preparation for Phase 2 of the EverQuest beta test, which '
     'begins early next week."'),
    (datetime.date(1998, 9, 14), datetime.date(1998, 10, 31), 'Phase 2',
     'After the week Phase 2 began (the September 4, 1998 message) and before Phase 3 (the November 4, 1998 '
     'message).'),
    (datetime.date(1998, 11, 4), datetime.date(1999, 1, 18), 'Phase 3',
     'The November 4, 1998 message: "This week, Phase 3 begins with an additional 4,000 testers."'),
    (datetime.date(1999, 1, 19), datetime.date(1999, 2, 7), 'Phase 3 (the 3.0 and 3.5 servers)',
     'The January 18, 1999 message: "Phase 3.5 will begin tomorrow"; the January 20, 1999 message: "a 3.0 server '
     'will remain in operation until Phase 4.0."'),
    (datetime.date(1999, 2, 10), datetime.date(1999, 3, 12), 'Phase 4',
     'The February 10, 1999 message: "Welcome to the EverQuest Phase 4 beta test!"; the March 9, 1999 message: '
     'the Phase 4 beta test "will end Friday at midnight."'),
]

EXPANSION_CHOICES = [
    ('beta',      'Beta'),  # before launch on March 16, 1999
    ('classic',   'Classic'),
    ('kunark',    'Ruins of Kunark'),
    ('velious',   'Scars of Velious'),
    ('luclin',    'Shadows of Luclin'),
    ('pop',       'Planes of Power'),
    ('ykesha',    'Legacy of Ykesha'),
    ('ldon',      'Lost Dungeons of Norrath'),
    ('gates',     'Gates of Discord'),
    ('omens',     'Omens of War'),
    ('dragons',   'Dragons of Norrath'),
    ('dod',       'Depths of Darkhollow'),
    ('por',       'Prophecy of Ro'),
    ('tss',       "The Serpent's Spine"),
    ('tbs',       'The Buried Sea'),
    ('sof',       'Secrets of Faydwer'),
    ('sod',       'Seeds of Destruction'),
    ('underfoot', 'Underfoot'),
    ('hot',       'House of Thule'),
    ('voa',       'Veil of Alaris'),
    ('rof',       'Rain of Fear'),
    ('cotf',      'Call of the Forsaken'),
    ('tds',       'The Darkened Sea'),
    ('tbm',       'The Broken Mirror'),
    ('eok',       'Empires of Kunark'),
    ('ros',       'Ring of Scale'),
    ('tbl',       'The Burning Lands'),
    ('tov',       'Torment of Velious'),
    ('cov',       'Claws of Veeshan'),
    ('tol',       'Terror of Luclin'),
    ('nos',       'Night of Shadows'),
    ('ls',        "Laurion's Song"),
    ('tob',       'The Outer Brood'),
    ('sor',       'Shattering of Ro'),
]

DATE_BASIS_CHOICES = [
    ('unknown', 'Not known'),
    ('live', 'The day the change went live'),
    ('posted', 'The day the message was posted'),
]


class PatchMessage(models.Model):
    title = models.CharField(max_length=255, unique=True)
    header = models.CharField(max_length=255, blank=True, default='',
                              help_text="The message's header line as written, which may give a different "
                                        "date or format than the title")
    body_markdown = MDTextField()
    body_plaintext = models.TextField(blank=True, null=True)
    patch_date = models.DateTimeField(null=False)
    patch_number_this_date = models.IntegerField(null=False, default=1) # sometimes there is more than one patch in a day
    patch_year = models.IntegerField(null=False, editable=False,
                                     help_text="The year the patch is from: the year of its patch date, "
                                               "kept in step with that date")
    patch_type = models.CharField(
        max_length=20, choices=PATCH_TYPE_CHOICES, default='patch',
        help_text='Patch, hotfix and change notice are patch history; news, press release and developer post are '
                  'context. ' + COLLECTION_RULE + ' The importer sets only patch, hotfix, press release and news: '
                  'set change notices and developer posts by hand.')
    expansion = models.CharField(max_length=20, choices=EXPANSION_CHOICES, blank=True, null=True)
    markdown_edited = models.BooleanField(default=False)
    tags = models.ManyToManyField('PatchTag', blank=True, related_name='patches')
    source_notes = models.TextField(blank=True, null=True)
    variant_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='variants',
                                   help_text='Another version of the same message: shorter, longer or reworded')
    date_basis = models.CharField(max_length=10, choices=DATE_BASIS_CHOICES, default='unknown',
                                  help_text='What the date is: the day the change went live, or the day the '
                                            'message was posted')
    slug = models.SlugField(max_length=255, null=False, unique=True)
    # When the message was added to the site and last changed. Empty on messages added before these were kept:
    # the times weren't recorded, and none is made up for them.
    created_at = models.DateTimeField(
        auto_now_add=True, null=True,
        help_text='When the message was added to the site; empty if it was added before this was recorded')
    updated_at = models.DateTimeField(
        auto_now=True, null=True,
        help_text='When the message was last changed; empty if it hasn\'t changed since this was recorded')
    text_corrected_at = models.DateTimeField(
        null=True, blank=True, editable=False,
        help_text="When the message's header or text was last corrected. Set when either changes on a message "
                  "already on the site; a data migration that corrects text sets it with mark_text_corrected().")
    # The published checksum of the text (patch/text_hash.py), kept in step by save() and mark_text_corrected()
    text_sha256 = models.CharField(
        max_length=64, blank=True, default='', editable=False, db_index=True,
        help_text="SHA-256 of the message's header and text in the canonical form published on its page "
                  "(patch/text_hash.py). Changes only when the text does; check_message_hashes checks it.")

    objects = PatchMessageQuerySet.as_manager()

    class Meta:
        indexes = [
            models.Index(fields=['patch_year']),
            models.Index(fields=['patch_date']),
        ]
        constraints = [
            # Previous and next follow (patch_date, patch_number_this_date), so no two messages may share both
            models.UniqueConstraint(fields=['patch_date', 'patch_number_this_date'], name='patch_unique_date_number',
                                    violation_error_message='Another message has this date and number on that '
                                                            'date. Give this one the next number.'),
        ]

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        # The text as loaded, to tell on saving whether it was corrected and what its checksum becomes
        instance._saved_raw = {f: instance.__dict__[f] for f in TEXT_FIELDS if f in instance.__dict__}
        return instance

    @staticmethod
    def _comparable(text) -> str:
        """Text as compared for a correction: line endings and the space at either end don't count, as the
        admin's text boxes change them (a browser sends \\r\\n, and the form strips the ends)."""
        return re.sub(r'\r\n?', '\n', text or '').strip()

    def _stored_text(self) -> dict:
        """The header and text as stored: as loaded, or read from the database for a field that wasn't loaded."""
        saved = self.__dict__.setdefault('_saved_raw', {})
        missing = [f for f in TEXT_FIELDS if f not in saved]
        if missing:
            stored = type(self)._base_manager.filter(pk=self.pk).values(*missing).first() or {}
            saved.update({f: stored.get(f) for f in missing})
        return {f: saved[f] for f in TEXT_FIELDS}

    def _text_saved(self, update_fields=None) -> list:
        """The text fields a save writes: those loaded on this instance, of update_fields when it's given."""
        return [f for f in TEXT_FIELDS if f in self.__dict__ and (update_fields is None or f in update_fields)]

    def _text_after_save(self, update_fields=None) -> dict | None:
        """The header and text the database will hold after this save, or None if the save writes neither."""
        fields = self._text_saved(update_fields)
        if not fields:
            return None
        if self._state.adding or self.pk is None:
            return {f: self.__dict__.get(f) for f in TEXT_FIELDS}
        stored = self._stored_text()
        return {f: self.__dict__[f] if f in fields else stored[f] for f in TEXT_FIELDS}

    def text_changed(self, update_fields=None) -> bool:
        """
        Whether saving would correct the header or text of a message already on the site: a change to either
        beyond line endings and the space at either end, or any change to the published checksum (so every
        new checksum is dated). Compares with the text as loaded, or as stored when it wasn't loaded; a new
        message's text is not a correction.
        """
        if self._state.adding or self.pk is None:
            return False
        after = self._text_after_save(update_fields)
        if after is None:
            return False
        stored = self._stored_text()
        if any(self._comparable(after[f]) != self._comparable(stored[f]) for f in TEXT_FIELDS):
            return True
        return message_sha256(after['header'], after['body_plaintext']) != \
            message_sha256(stored['header'], stored['body_plaintext'])

    def save(self, *args, **kwargs):
        # The year the patch is from, read from its own date (not the day it was saved)
        self.patch_year = patch_day(self.patch_date).year
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'patch_date' in update_fields:
            kwargs['update_fields'] = update_fields = {*update_fields, 'patch_year'}
        if self.text_changed(update_fields):
            self.text_corrected_at = timezone.now()
            if update_fields is not None:
                kwargs['update_fields'] = update_fields = {*update_fields, 'text_corrected_at'}
        # The published checksum, kept in step with the text whenever the text is written
        after = self._text_after_save(update_fields)
        if after is not None:
            checksum = message_sha256(after['header'], after['body_plaintext'])
            if checksum != self.text_sha256:
                self.text_sha256 = checksum
                if update_fields is not None:
                    kwargs['update_fields'] = update_fields = {*update_fields, 'text_sha256'}
        saved = self._text_saved(update_fields)
        super().save(*args, **kwargs)
        self.__dict__.setdefault('_saved_raw', {}).update({f: self.__dict__[f] for f in saved})

    @property
    def text_url(self) -> str:
        """The message's canonical text as plain UTF-8, whose SHA-256 is text_sha256: /patch/view/<slug>.txt."""
        return reverse('patch:text', kwargs={'slug': self.slug})

    @property
    def canonical_text(self) -> str:
        """The text its checksum is taken over (patch.text_hash). Never stored; the stored text is unchanged."""
        return canonical_text(self.header, self.body_plaintext)

    def clean(self):
        super().clean()
        # Another version of a message is the same kind of message: both patch history, or both context
        if self.variant_of_id and self.variant_of is not None and self.variant_of.collection != self.collection:
            raise ValidationError({'variant_of': (
                f'This message is {self.collection_label.lower()} and that one is '
                f'{self.variant_of.collection_label.lower()}: another version of a message is in the same '
                f'collection. Change the type of one of them first.')})
        if self.pk and self.variants.exclude(patch_type__in=COLLECTION_TYPES[self.collection]).exists():
            raise ValidationError({'patch_type': (
                f'Other versions of this message are in the other collection, so this one can\'t be '
                f'{self.collection_label.lower()}: another version of a message is in the same collection.')})

    @property
    def collection(self) -> str:
        """PATCH_HISTORY or CONTEXT, from the type."""
        return collection_of(self.patch_type)

    @property
    def search_title(self) -> str:
        """The page's title for search results and tabs: EverQuest and the type in searchers' words, then the
        message's own title. A title that already says what it is ("Hotfix Notes: December 8, 2026", "Game Update
        Notes: ...") keeps its own words. Site metadata only: the message's title is unchanged."""
        title = ' '.join(self.title.split()).rstrip(':').strip()
        label = SEARCH_LABELS.get(self.patch_type, 'Patch Notes')
        # "Hotfix Notes: ..." (not the colon in a time, 7:00am), or "Hotfix for July 8, 2010": it says it already
        if title.lower().startswith('everquest'):  # "EverQuest Third Anniversary State of the Game, ..."
            return title
        if ': ' in title or title.lower().startswith(label.split()[0].lower()):
            return f'EverQuest {title}'
        return f'EverQuest {label}: {title}'

    @property
    def beta_phase(self) -> dict | None:
        """The beta phase a beta message's date falls in, with the words that show it, or None."""
        if self.expansion != 'beta' or not self.patch_date:
            return None
        day = self.patch_date.astimezone(datetime.timezone.utc).date() if self.patch_date.tzinfo else self.patch_date.date()
        for first, last, name, evidence in BETA_PHASES:
            if first <= day <= last:
                return {'name': name, 'evidence': evidence}
        return None

    @property
    def collection_label(self) -> str:
        """'Patch history' or 'Context'."""
        return COLLECTION_LABELS[self.collection]

    @property
    def is_context(self) -> bool:
        return self.collection == CONTEXT

    @property
    def short_description(self):
        return truncatewords(self.body_plaintext, 20)

    @property
    def text_as_written(self):
        """The message as the archive writes it: its header line between dashed rules, then its text."""
        body = self.body_plaintext or ''
        if not self.header:
            return body
        rule, nl = '-' * 30, '\r\n' if '\r\n' in body else '\n'  # the text's own line endings
        return f'{rule}{nl}{self.header}{nl}{rule}{nl}{nl}{body}'

    @cached_property
    def credited_source(self):
        """The source credited: the first in the list, which is the earliest copy found, or None."""
        return next(iter(self.sources.all()), None)

    @cached_property
    def other_sources(self):
        """The other copies of the text that are known, after the credited source."""
        return list(self.sources.all())[1:]

    @property
    def translated_from(self):
        """The language the site's text was translated from, as its credited source gives it; '' for English."""
        return self.credited_source.translated_from if self.credited_source else ''

    def other_versions(self):
        """The other versions of this message: the one it is a version of, and the versions of either."""
        main = self.variant_of or self
        versions = [main] + list(main.variants.order_by('patch_date', 'patch_number_this_date'))
        return [m for m in versions if m.pk != self.pk]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('patch:view', kwargs={'slug': self.slug})

class Comment(models.Model):
    patch_message = models.ForeignKey(PatchMessage,on_delete=models.CASCADE,related_name='comments')
    username = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name='comments')
    subject = models.CharField(max_length=255, blank=True, default='')
    body = MDTextField()
    created_on = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=False)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')

    class Meta:
        ordering = ['created_on']

    def __str__(self):
        return 'Comment {} by {}'.format(self.body, self.username)


class CorrectionReport(models.Model):
    """A visitor's report of a mistake in a message, for staff to review. Never shown on the site."""
    KIND_CHOICES = [
        ('source', 'Wrong or missing source'),
        ('date', 'Wrong date'),
        ('topic', 'Wrong topic'),
        ('text', 'Text error: a typo, or text missing or extra compared with a source'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('new', 'New'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('done', 'Done'),
    ]
    DETAILS_MAX_LENGTH = 2000

    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='correction_reports')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    details = models.TextField(max_length=DETAILS_MAX_LENGTH)
    evidence_url = models.URLField(max_length=500, blank=True, default='',
                                   help_text='Where the reporter found the correct information')
    # Kept when the account is deleted: the report is about the archive, not the account
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                 related_name='patch_correction_reports')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='new')
    staff_note = models.TextField(blank=True, default='', help_text='For staff only; never shown to visitors')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='reviewed_patch_correction_reports')

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['status', 'created_at'])]
        verbose_name = 'correction report'

    def __str__(self):
        return f'{self.get_kind_display()}: {self.patch_message}'


class SourceProfile(models.Model):
    """
    What one source is, for the sources table on the coverage page. Matched to messages' sources by name, so the
    name must be exactly the one their sources use.
    """
    name = models.CharField(max_length=100, unique=True, help_text="Exactly as the messages' sources name it")
    key = models.SlugField(
        max_length=100, unique=True, blank=True,
        help_text="The source page's address, /patch/source/<key>/. Made from the name when the profile is "
                  "added, if left blank, and never changed after: renaming the source keeps its address.")
    description = models.TextField(help_text='One or two plain sentences: what it is, and in what form it was used')
    home_url = models.URLField(max_length=500, blank=True, default='', help_text='Its main address, if it has one')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # The key is made once, when there is none; a saved key is never made again from the name
        if not self.key:
            self.key = self.unused_key(source_key(self.name))
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = {*update_fields, 'key'}
        super().save(*args, **kwargs)

    def unused_key(self, key: str) -> str:
        """key, or if another profile has it, key-2, key-3 and so on: the first no other profile has."""
        longest = self._meta.get_field('key').max_length
        key = key[:longest]
        taken = set(SourceProfile.objects.exclude(pk=self.pk).values_list('key', flat=True))
        candidate, n = key, 1
        while candidate in taken:
            n += 1
            suffix = f'-{n}'
            candidate = key[:longest - len(suffix)] + suffix
        return candidate


class CorrectionRateLimit(models.Model):
    """A higher (or lower) number of correction reports an hour for one account, set by staff."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='patch_correction_rate_limit')
    reports_per_hour = models.PositiveSmallIntegerField(
        help_text='How many correction reports this account may send in an hour (everyone else: 5).')
    note = models.CharField(max_length=255, blank=True, default='', help_text='Why, for staff')

    class Meta:
        verbose_name = 'correction rate limit'

    def __str__(self):
        return f'{self.user}: {self.reports_per_hour} an hour'


class PatchTag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class PatchSource(models.Model):
    """
    A place the message's text was found. The first, by position, is the source credited: the earliest copy
    found. The others are later or undated copies, kept so every place the text is known from is listed.
    """
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='sources')
    position = models.PositiveSmallIntegerField(
        default=0, help_text='Its place in the list. The first is credited as the source, so put the earliest '
                             'copy found first.')
    name = models.CharField(max_length=100, help_text='Where the text was found, such as Allakhazam or the '
                                                      'Daybreak Games forums')
    url = models.URLField(max_length=500, blank=True, default='', help_text='The page or file it was found on')
    translated_from = models.CharField(max_length=50, blank=True, default='',
                                       help_text='The language this copy is in, if it is a translation, such as '
                                                 'Japanese. Leave empty for the original English.')
    posted = models.CharField(max_length=100, blank=True, default='',
                              help_text='When this copy was posted, as it gives it, such as '
                                        '"April 28, 1999 at 22:37 CST"')
    note = models.CharField(max_length=255, blank=True, default='',
                            help_text='Anything else about this copy, such as that it has only part of the text')

    class Meta:
        ordering = ['position', 'id']
        indexes = [models.Index(fields=['patch_message', 'position'])]

    def __str__(self):
        return self.name


class PatchLineNote(models.Model):
    """
    A note that is about particular lines of the message's text, as the plain-text view numbers them: it points to
    the note (the message's notes, or one source's note) and to the lines, with words from the first line that
    show the lines are the ones meant. The page marks the lines with a dagger linked to the note, links the note to
    the lines, and says so in the citation box when the lines selected include them. The note's own text isn't
    copied here.
    """
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='line_notes')
    first_line = models.PositiveIntegerField(help_text='The first line the note is about, as the plain text numbers it')
    last_line = models.PositiveIntegerField(help_text='The last line it is about: the same as the first for one line')
    quote = models.CharField(max_length=255, help_text='Words on the first line, as written there, that show it is '
                                                       'the line meant')
    source = models.ForeignKey(PatchSource, null=True, blank=True, on_delete=models.CASCADE,
                               related_name='line_notes',
                               help_text="The source whose note this is; empty for the message's own notes")

    class Meta:
        ordering = ['first_line', 'last_line', 'id']

    def __str__(self):
        return f'{self.patch_message.slug} {self.lines_label}'

    @property
    def lines_label(self) -> str:
        """'line 14' or 'lines 105–117'."""
        if self.first_line == self.last_line:
            return f'line {self.first_line}'
        return f'lines {self.first_line}–{self.last_line}'

    @property
    def lines_hash(self) -> str:
        """The plain text's link to the lines: #L14 or #L105-L117."""
        if self.first_line == self.last_line:
            return f'#L{self.first_line}'
        return f'#L{self.first_line}-L{self.last_line}'

    @property
    def note_id(self) -> str:
        """The id of the note on the message's page: note-message, or note-source-<position>."""
        return f'note-source-{self.source.position}' if self.source_id else 'note-message'

    @property
    def note_text(self) -> str:
        return self.source.note if self.source_id else self.patch_message.source_notes

    def problem(self) -> str:
        """Why the note's lines don't hold up against the text now ('' if they do): for a check after a correction."""
        from .templatetags.patch_lines import text_lines
        lines = text_lines(self.patch_message.text_as_written)
        if not 1 <= self.first_line <= self.last_line <= len(lines):
            return f'{self.lines_label} is not within the text\'s {len(lines)} lines'
        if ' '.join(self.quote.split()) not in ' '.join(lines[self.first_line - 1].split()):
            return f'line {self.first_line} no longer has "{self.quote}"'
        if not self.note_text:
            return 'the note it points to is empty'
        return ''


class PatchReference(models.Model):
    """
    One message referring to another, with the evidence: the lines of the referring message that do it and words
    from them, as written (for example "The Feign Death changes which were mentioned on November 16th are now live."
    in a December 1, 1999 message, referring to the November 16 notice). Only references the words make plain are
    recorded. Both messages' pages show it, each linking to the other and to the lines.
    """
    from_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='references_made',
                                     help_text='The message whose words refer to the other')
    first_line = models.PositiveIntegerField(help_text='The first line of the words, as the plain text numbers it')
    last_line = models.PositiveIntegerField(help_text='The last line of the words: the same as the first for one')
    quote = models.CharField(max_length=500, help_text='The words, as written, from the first line on (line breaks '
                                                       'as spaces)')
    to_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='references_received',
                                   help_text='The message they refer to')

    class Meta:
        ordering = ['first_line', 'id']
        constraints = [models.UniqueConstraint(fields=['from_message', 'first_line', 'to_message'],
                                               name='patch_reference_once')]

    def __str__(self):
        return f'{self.from_message.slug} {self.lines_label} → {self.to_message.slug}'

    @property
    def lines_label(self) -> str:
        if self.first_line == self.last_line:
            return f'line {self.first_line}'
        return f'lines {self.first_line}–{self.last_line}'

    @property
    def lines_hash(self) -> str:
        if self.first_line == self.last_line:
            return f'#L{self.first_line}'
        return f'#L{self.first_line}-L{self.last_line}'

    def problem(self) -> str:
        """Why the reference doesn't hold up against the text now ('' if it does)."""
        from .templatetags.patch_lines import text_lines
        if self.from_message_id == self.to_message_id:
            return 'it refers to its own message'
        lines = text_lines(self.from_message.text_as_written)
        if not 1 <= self.first_line <= self.last_line <= len(lines):
            return f'{self.lines_label} is not within the text\'s {len(lines)} lines'
        words = ' '.join(' '.join(lines[self.first_line - 1:self.last_line]).split())
        if ' '.join(self.quote.split()) not in words:
            return f'{self.lines_label} no longer have "{self.quote}"'
        return ''


def credited_source_field(field: str):
    """A subquery for one field of each message's credited source, for annotating a PatchMessage queryset."""
    return Subquery(PatchSource.objects.filter(patch_message=OuterRef('pk'))
                    .order_by('position', 'id').values(field)[:1])


class PatchDateClaim(models.Model):
    """A date another archive gives for a message, when it differs from the site's."""
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='date_claims')
    claimed_date = models.DateField(help_text='The date that archive gives')
    source_name = models.CharField(max_length=100, help_text='The archive, such as the Project 1999 wiki')
    source_url = models.URLField(max_length=500, blank=True, default='')
    note = models.CharField(max_length=255, blank=True, default='', help_text='Why the dates differ, if known')

    class Meta:
        ordering = ['claimed_date', 'id']
        verbose_name = 'date given elsewhere'
        verbose_name_plural = 'Dates given elsewhere'

    def __str__(self):
        return f'{self.claimed_date} ({self.source_name})'


class KnownMissingMessage(models.Model):
    """A message known from another archive that isn't on the site yet. Delete it once it is added."""
    date = models.DateField(null=True, blank=True, help_text='Leave empty if the message is undated')
    description = models.CharField(max_length=255, help_text='What it is, such as "Emergency patch"')
    patch_type = models.CharField(
        max_length=20, choices=PATCH_TYPE_CHOICES, default='patch',
        help_text='What it would be on the site, which gives its collection, as for a message. ' + COLLECTION_RULE)
    source_name = models.CharField(max_length=100)
    source_url = models.URLField(max_length=500, blank=True, default='')
    translated_from = models.CharField(max_length=50, blank=True, default='',
                                       help_text='The language the only known copy is in or was translated from')
    note = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['date', 'id']
        verbose_name = 'known missing message'

    def __str__(self):
        return f'{self.date} {self.description}'

    @property
    def collection(self) -> str:
        return collection_of(self.patch_type)


class PathRedirect(models.Model):
    """
    An address on the site that has moved. A request for old_path that would otherwise be a 404 is sent to
    new_path instead (patch.middleware.PathRedirectMiddleware). For any page of the site; a patch message
    whose slug changed has a PatchSlugRedirect instead.
    """
    old_path = models.CharField(
        max_length=255, unique=True,
        help_text="The address that moved: a path from the site's root, such as /patch/old-page/, without the "
                  "domain or query string")
    new_path = models.CharField(
        max_length=500, blank=True,
        help_text='Where it is now: a path such as /patch/new-page/, or a full address. Blank: the page is '
                  'gone (410 Gone)')
    permanent = models.BooleanField(default=True, help_text='Checked: 301, moved for good. Unchecked: 302')
    note = models.CharField(max_length=255, blank=True, default='', help_text='Why it moved, for staff')

    class Meta:
        ordering = ['old_path']

    def __str__(self):
        return f'{self.old_path} → {self.new_path or "(gone)"}'

    def clean(self):
        from django.core.exceptions import ValidationError
        if not self.old_path.startswith('/'):
            raise ValidationError({'old_path': 'Start the path with /.'})
        if '?' in self.old_path or '#' in self.old_path:
            raise ValidationError({'old_path': 'Leave out the query string and fragment: only the path is matched.'})
        if self.new_path == self.old_path:
            raise ValidationError({'new_path': 'This is the address that moved.'})


class PatchSlugRedirect(models.Model):
    """An earlier address of a patch message, kept so links and citations to it still work."""
    old_slug = models.SlugField(max_length=255, unique=True)
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='old_slugs')

    def __str__(self):
        return f'{self.old_slug} → {self.patch_message.slug}'


class SourceArtifact(models.Model):
    """
    A file a reader can fetch byte for byte from a fixed public address, identified by the SHA-256 of its bytes: a
    file at a pinned commit of a public GitHub repository (patcheq, Dolalin's eq-archives), or an Internet Archive
    capture as the site served it (an id_ address). The archive never stores or serves the file: it records the
    checksum, size and address, when the file came to be (the commit's date, or the capture's), and the message
    sources it provably supports. Saves made while signed in, forum saves and their cleaned copies are never
    recorded here. Staff only until published.
    """
    KIND_CHOICES = [(GIT, 'A file at a pinned commit of a public GitHub repository'),
                    (WAYBACK, 'An Internet Archive capture, as the site served it')]

    sha256 = models.CharField(
        max_length=64, unique=True, editable=False,
        validators=[RegexValidator(r'^[0-9a-f]{64}$', 'A SHA-256 checksum: 64 lower-case hex digits.')],
        help_text="The SHA-256 of the file's bytes, as fetched: its identity and its address. Never changed.")
    size = models.PositiveBigIntegerField(editable=False, help_text='Its size in bytes')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, editable=False)
    fetch_url = models.URLField(
        max_length=1000, editable=False,
        help_text='The pinned address that returns exactly these bytes: raw.githubusercontent.com at a commit, or '
                  'a web.archive.org id_ capture')
    repository = models.CharField(max_length=200, blank=True, default='', editable=False,
                                  help_text='For a repository file: owner/name on GitHub')
    commit = models.CharField(max_length=40, blank=True, default='', editable=False,
                              help_text='For a repository file: the commit that gave the file these bytes')
    path = models.CharField(max_length=500, blank=True, default='', editable=False,
                            help_text="For a repository file: its path in the repository")
    original_url = models.URLField(max_length=1000, blank=True, default='', editable=False,
                                   help_text='For a capture: the address captured, as the Internet Archive records it')
    timestamp = models.CharField(max_length=14, blank=True, default='', editable=False,
                                 help_text="For a capture: the capture's 14-digit timestamp (UTC)")
    also_at = models.TextField(
        blank=True, default='', editable=False,
        help_text='Other pinned addresses found to return the same bytes, one a line (another capture with the '
                  'same bytes)')
    dated = models.DateTimeField(
        editable=False,
        help_text="When these bytes came to be where they're fetched from: the commit's date for a repository "
                  "file, the capture's time for a capture")
    source = models.ForeignKey(
        SourceProfile, null=True, blank=True, on_delete=models.SET_NULL, related_name='artifacts',
        help_text='The source it is a copy from, if it is one the archive describes')
    copies = models.ManyToManyField(
        PatchSource, blank=True, related_name='artifacts',
        help_text="Messages' sources this file provably is: the same address, and for a capture of a page, the "
                  "message's text found in it")
    published = models.BooleanField(
        default=False, help_text='Shown to everyone when checked; only staff see it until then')
    note = models.CharField(max_length=255, blank=True, default='', help_text='Anything else about it, in one line')
    registered_at = models.DateTimeField(auto_now_add=True, help_text='When it was registered here')

    class Meta:
        ordering = ['kind', 'repository', 'path', 'original_url', 'dated', 'sha256']
        verbose_name = 'source artifact'

    def __str__(self):
        return f'{self.label} ({self.sha256[:12]})'

    def get_absolute_url(self):
        return reverse('artifact:detail', kwargs={'sha256': self.sha256})

    @property
    def label(self) -> str:
        """What the file is, in a few words: the repository's file, or the page captured."""
        if self.kind == GIT:
            return f'{self.repository.split("/")[-1]}/{self.path}'
        return self.original_url

    @property
    def viewer_url(self) -> str:
        """The file for people: its page on GitHub at the commit, or the capture in the Internet Archive's viewer."""
        if self.kind == GIT:
            return github_blob_url(self.repository, self.commit, self.path)
        return wayback_view_url(self.timestamp, self.original_url)

    def other_copies(self):
        """
        Other registered files of the same repository file or the same page captured, whose bytes differ (the same
        bytes would be this record): another version, or a copy with other line endings. Both are kept and listed.
        """
        others = SourceArtifact.objects.exclude(pk=self.pk).filter(kind=self.kind)
        if self.kind == GIT:
            return list(others.filter(repository__iexact=self.repository, path=self.path).order_by('dated'))
        return [a for a in others.order_by('dated') if same_address(a.original_url, self.original_url)]


class MessageImport(models.Model):
    """
    A message import_patches added from a registered file: which file, at which commit, it read the text from.
    Recorded from migration 0091 on; earlier imports weren't recorded, and none is made up for them.
    """
    artifact = models.ForeignKey(SourceArtifact, on_delete=models.PROTECT, related_name='imports')
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='imports')
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['imported_at', 'id']
        constraints = [models.UniqueConstraint(fields=['artifact', 'patch_message'], name='patch_import_once')]

    def __str__(self):
        return f'{self.patch_message.slug} from {self.artifact}'
