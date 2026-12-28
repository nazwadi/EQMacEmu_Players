from django.conf import settings
from django.db import models
from django.urls import reverse
from mdeditor.fields import MDTextField
from django.template.defaultfilters import truncatewords

from django.contrib.auth.models import User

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
    patch_year = models.IntegerField(null=False, default=1999)
    patch_type = models.CharField(max_length=20, choices=PATCH_TYPE_CHOICES, default='patch')
    expansion = models.CharField(max_length=20, choices=EXPANSION_CHOICES, blank=True, null=True)
    markdown_edited = models.BooleanField(default=False)
    tags = models.ManyToManyField('PatchTag', blank=True, related_name='patches')
    source_notes = models.TextField(blank=True, null=True)
    source_name = models.CharField(max_length=100, blank=True, default='',
                                   help_text='Where this text was found, such as Allakhazam or the Daybreak Games '
                                             'forums. Leave empty if it isn\'t known.')
    source_url = models.URLField(max_length=500, blank=True, default='', help_text='The page or file it was found on')
    translated_from = models.CharField(max_length=50, blank=True, default='',
                                       help_text='The language this text was translated from, such as Japanese. '
                                                 'Leave empty if it is the original English.')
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


class PatchTag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    def __str__(self):
        return self.name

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
