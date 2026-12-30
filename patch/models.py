from django.conf import settings
from django.db import models
from django.db.models import OuterRef, Subquery
from django.utils.functional import cached_property
from django.urls import reverse
from mdeditor.fields import MDTextField
from django.template.defaultfilters import truncatewords

from django.contrib.auth.models import User

from .utils import patch_day

PATCH_TYPE_CHOICES = [
    ('patch', 'Patch'),
    ('hotfix', 'Hotfix'),
    ('press_release', 'Press Release'),
    ('news', 'News'),
]

EXPANSION_CHOICES = [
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
    patch_type = models.CharField(max_length=20, choices=PATCH_TYPE_CHOICES, default='patch')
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

    def save(self, *args, **kwargs):
        # The year the patch is from, read from its own date (not the day it was saved)
        self.patch_year = patch_day(self.patch_date).year
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'patch_date' in update_fields:
            kwargs['update_fields'] = {*update_fields, 'patch_year'}
        super().save(*args, **kwargs)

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
    description = models.TextField(help_text='One or two plain sentences: what it is, and in what form it was used')
    home_url = models.URLField(max_length=500, blank=True, default='', help_text='Its main address, if it has one')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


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


class PatchSlugRedirect(models.Model):
    """An earlier address of a patch message, kept so links and citations to it still work."""
    old_slug = models.SlugField(max_length=255, unique=True)
    patch_message = models.ForeignKey(PatchMessage, on_delete=models.CASCADE, related_name='old_slugs')

    def __str__(self):
        return f'{self.old_slug} → {self.patch_message.slug}'
