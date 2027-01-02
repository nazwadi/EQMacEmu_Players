from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from patch.models import PATCH_HISTORY_ONLY

PATCH_HISTORY_ROLE_CHOICES = [
    ('introduced', 'Introduced'),
    ('updated', 'Updated'),
]


class ZonePage(models.Model):
    """
    The zone guide's text as it was first kept: eight fixed fields per zone. Its rows were copied byte for byte into
    ZoneGuide, ZoneSection and ZoneFact (migration 0006_copy_zone_pages, checked by `manage.py zone_guide_check`);
    the pages read those now. This table is kept, read-only in the admin, until the owner decides to drop it.
    """
    def __str__(self):
        return str(self.id)

    id = models.AutoField(primary_key=True)
    short_name = models.CharField(max_length=32, null=True, blank=True, default=None)
    level_of_monsters = models.TextField(null=True, blank=True, default=None)
    types_of_monsters = models.TextField(null=True, blank=True, default=None)
    description = models.TextField(blank=True)
    map = models.TextField(blank=True)
    dangers = models.TextField(blank=True)
    benefits = models.TextField(blank=True)
    travel_to_from = models.TextField(blank=True)
    history_lore = models.TextField(blank=True)


class ZonePatchHistory(models.Model):
    """
    Links a zone (by short_name) to a patch message that changed it.

    Zones were introduced with their expansion. Only use role='introduced'
    when a specific patch note documents a zone opening or becoming accessible
    mid-expansion. The common case is role='updated' (mob changes, loot,
    zone connections, content additions, etc.).
    """
    zone_short_name = models.CharField(
        max_length=32,
        help_text="Zone short name (e.g. 'qeynos', 'commons'). Matches zone.short_name in the game DB.",
    )
    zone_long_name = models.CharField(
        max_length=128,
        help_text="Denormalized display name (game DB is read-only).",
    )
    patch = models.ForeignKey(
        'patch.PatchMessage',
        on_delete=models.CASCADE,
        related_name='zone_history',
        limit_choices_to=PATCH_HISTORY_ONLY,  # patches, hotfixes and change notices
    )
    role = models.CharField(
        max_length=10,
        choices=PATCH_HISTORY_ROLE_CHOICES,
        default='updated',
        help_text=(
            "Use 'Updated' for content/mob/loot changes documented in the patch. "
            "Only use 'Introduced' when a zone opened mid-expansion via this patch."
        ),
    )
    notes = models.TextField(
        blank=True,
        help_text="What changed and how this may differ from P99 wiki or Allakhazam.",
    )

    def __str__(self):
        return f"{self.zone_long_name} ({self.zone_short_name}) — {self.get_role_display()} in {self.patch.title}"

    class Meta:
        verbose_name = 'Zone Patch History'
        verbose_name_plural = 'Zone Patch Histories'
        unique_together = ['zone_short_name', 'patch', 'role']
        ordering = ['patch__patch_date']


# -- the zone guide: editorial text about a zone, written by the site's editors ---------------------------------

# The zone page's standard headings a guide section can be placed under: (placement, heading on the page). Their
# order here is the page's order, the Project 1999 Wiki's zone page order with the site's own sections added: the
# overview is the text under the title, then Map, Camps, Dangers, Benefits, Traveling To and From, (the game data's
# "What's in this zone?", with the site's quests as its last tab), History and lore and How this zone changed.
GUIDE_PLACEMENTS = [
    ('overview', 'Overview'),
    ('map', 'Map'),
    ('camps', 'Camps'),
    ('dangers', 'Dangers'),
    ('benefits', 'Benefits'),
    ('travel', 'Traveling To and From'),
    ('lore', 'History and lore'),
    ('changes', 'How this zone changed'),
]

# Anchors the zone page uses itself, which a guide section's anchor must not take (see zones/views.py), and the
# prefixes of its row anchors (spawn-123, npc-123...)
RESERVED_ANCHORS = {'contents', 'summary', 'facts', 'map', 'maps', 'map-labels', 'marked', 'npcs', 'spawn-points',
                    'items', 'ground-spawns', 'fishing-foraging', 'fishing', 'foraging', 'merchants', 'quests',
                    'quests-starting', 'quests-involving', 'patch-messages', 'content-flags', 'zone-lines',
                    'whats-in-this-zone', 'interactive-map'} | {p for p, _ in GUIDE_PLACEMENTS}
ROW_ANCHOR_PREFIXES = ('spawn-', 'npc-', 'item-', 'ground-', 'merchant-', 'exit-', 'fishing-', 'forage-', 'flag-',
                       'quest-', 'guide-fact-')


def is_placeholder(text):
    """A stored value that only says there is nothing ("None"), shown as no value; the stored text is kept."""
    return text is None or text.strip() in ('', 'None')


class ZoneGuide(models.Model):
    """A zone's guide: its sections and summary facts, edited together in the admin."""
    short_name = models.CharField(
        max_length=32, unique=True,
        help_text="The zone's short name (e.g. 'sebilis'), as zone.short_name in the game database.")
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['short_name']
        verbose_name = 'Zone guide'

    def __str__(self):
        return self.short_name

    def get_absolute_url(self):
        return reverse('zones:view', args=[self.short_name])


class ZoneSection(models.Model):
    """
    A section of a zone's guide: a heading the editor writes, under one of the zone page's standard headings, in
    order, with a permanent anchor (/zones/view/<short_name>#<anchor>) and an optional source.
    """
    guide = models.ForeignKey(ZoneGuide, on_delete=models.CASCADE, related_name='sections')
    placement = models.CharField(max_length=16, choices=GUIDE_PLACEMENTS,
                                 help_text='The standard heading of the zone page this section sits under.')
    heading = models.CharField(max_length=200, blank=True,
                               help_text='Leave empty for text that runs on directly under the standard heading.')
    anchor = models.SlugField(
        max_length=80, blank=True, null=True,
        help_text='The section\'s address on the page (#anchor). Made from the heading when the section is first '
                  'saved, then kept as it is, so links to it keep working. Change it only if nothing links to it.')
    order = models.PositiveSmallIntegerField(default=0, help_text='Lower numbers come first under their heading.')
    body = models.TextField(help_text='HTML, shown as written.')
    columns = models.BooleanField(
        default=False, verbose_name='Body is a row of columns',
        help_text='Tick for HTML laid out in Bootstrap columns (div class="col ..."), as the annotated maps are.')
    source = models.TextField(blank=True, help_text='Where the text comes from, if it is not the editors\' own '
                                                     '(shown under the section). HTML allowed.')
    migrated_from = models.CharField(
        max_length=40, blank=True, editable=False,
        help_text='The ZonePage field this text was copied from (zones_zonepage.<field>), if any.')
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['guide', 'order', 'id']
        constraints = [models.UniqueConstraint(fields=['guide', 'anchor'], name='zones_section_unique_anchor')]

    def __str__(self):
        return f'{self.guide.short_name}: {self.heading or self.get_placement_display()}'

    @property
    def shows(self):
        return not is_placeholder(self.body)

    def clean(self):
        from django.core.exceptions import ValidationError
        anchor = self.anchor
        if anchor and (anchor in RESERVED_ANCHORS or anchor.startswith(ROW_ANCHOR_PREFIXES)):
            raise ValidationError({'anchor': f'"{anchor}" is an address the zone page uses itself; choose another.'})

    def default_anchor(self):
        """The anchor a new section gets: guide-<heading>, or guide-<placement> for a section without a heading."""
        base = slugify(self.heading)[:60] or self.placement
        return f'guide-{base}'

    def save(self, *args, **kwargs):
        if not self.anchor:
            anchor, n = self.default_anchor(), 2
            taken = set(ZoneSection.objects.filter(guide_id=self.guide_id).exclude(pk=self.pk)
                        .values_list('anchor', flat=True))
            candidate = anchor
            while candidate in taken:
                candidate, n = f'{anchor}-{n}', n + 1
            self.anchor = candidate
        super().save(*args, **kwargs)


class ZoneFact(models.Model):
    """A fact in the zone page's summary box that the game data doesn't give, with a label the editor writes."""
    guide = models.ForeignKey(ZoneGuide, on_delete=models.CASCADE, related_name='facts')
    label = models.CharField(max_length=100, help_text='e.g. Level of monsters, Types of monsters, Notable NPCs, '
                                                       'Unique Items, City races.')
    value = models.TextField(blank=True, help_text='HTML, shown as written; a fact left empty is not shown.')
    order = models.PositiveSmallIntegerField(default=0)
    source = models.TextField(blank=True, help_text='Where the fact comes from, if it is not the editors\' own.')
    migrated_from = models.CharField(max_length=40, blank=True, editable=False)

    class Meta:
        ordering = ['guide', 'order', 'id']

    def __str__(self):
        return f'{self.guide.short_name}: {self.label}'

    @property
    def shows(self):
        return not is_placeholder(self.value)


# -- how a zone changed: dated entries the editors write, each with its citations -------------------------------

ZONE_CHANGE_EXPANSIONS = [(0, 'Classic'), (1, 'Kunark'), (2, 'Velious'), (3, 'Luclin'), (4, 'Planes of Power')]


class ZoneChange(models.Model):
    """
    One change to a zone, as the editors summarise it under "How this zone changed": when (a date, an expansion,
    or both; at least one) and what, with its citations (ZoneCitation). Patch messages already linked to the zone
    (ZonePatchHistory) show there as entries of their own.
    """
    guide = models.ForeignKey(ZoneGuide, on_delete=models.CASCADE, related_name='changes')
    when_date = models.DateField(null=True, blank=True, verbose_name='Date',
                                 help_text='The day the change happened, if known.')
    when_expansion = models.SmallIntegerField(
        null=True, blank=True, choices=ZONE_CHANGE_EXPANSIONS, verbose_name='Expansion',
        help_text='The expansion it came with or during, when the day is not known (or as well as it).')
    summary = models.TextField(help_text='What changed, in a sentence or two. Plain text.')
    order = models.PositiveSmallIntegerField(default=0, help_text='Orders entries with the same date or expansion.')
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['guide', 'when_date', 'when_expansion', 'order', 'id']
        verbose_name = 'Zone change'
        constraints = [models.CheckConstraint(
            condition=models.Q(when_date__isnull=False) | models.Q(when_expansion__isnull=False),
            name='zones_change_has_a_when')]

    def __str__(self):
        when = self.when_date.isoformat() if self.when_date else self.get_when_expansion_display()
        return f'{self.guide.short_name} ({when}): {self.summary[:60]}'

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.when_date is None and self.when_expansion is None:
            raise ValidationError('Give the date of the change, its expansion, or both.')

    def get_absolute_url(self):
        return reverse('zones:view', args=[self.guide.short_name]) + '#changes'


class ZoneCitation(models.Model):
    """
    A citation for a zone change entry or a guide section (one of the two): a patch message on the site, or a
    source written out (text, with a link if it has one). Shown numbered, [1], [2], in its order.
    """
    change = models.ForeignKey(ZoneChange, on_delete=models.CASCADE, null=True, blank=True,
                               related_name='citations')
    section = models.ForeignKey(ZoneSection, on_delete=models.CASCADE, null=True, blank=True,
                                related_name='citations')
    patch = models.ForeignKey('patch.PatchMessage', on_delete=models.PROTECT, null=True, blank=True,
                              related_name='zone_citations', verbose_name='Patch message',
                              help_text='A message in the archive. Leave empty to write the source out instead.')
    text = models.TextField(blank=True, help_text='The source written out (a page, a post, a book), when it is not '
                                                  'a message in the archive. Plain text.')
    url = models.URLField(blank=True, max_length=500, verbose_name='URL', help_text='Its address, if it has one.')
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Zone citation'
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(change__isnull=False, section__isnull=True) |
                           models.Q(change__isnull=True, section__isnull=False)),
                name='zones_citation_for_one_thing'),
            models.CheckConstraint(condition=models.Q(patch__isnull=False) | ~models.Q(text=''),
                                   name='zones_citation_has_a_source'),
        ]

    def __str__(self):
        return self.patch.title if self.patch_id else self.text[:80]

    def clean(self):
        from django.core.exceptions import ValidationError
        if not self.patch_id and not (self.text or '').strip():
            raise ValidationError('A citation needs a patch message or the source written out.')

    @property
    def link(self):
        """Where the citation leads: the patch message's page, or its URL ('' for none)."""
        if self.patch_id:
            return self.patch.get_absolute_url()
        return self.url


# -- experience modifiers recorded for servers other than TAKP's own source -----------------------------------

ZEM_KINDS = [
    ('standard', 'Standard value'),
    ('hot_zone', 'Hot zone (a short-lived change)'),
    ('event', 'Other short-lived change'),
]


class ZoneExperienceModifier(models.Model):
    """
    A zone's experience modifier on a server, as a source records it: a standard value, or a short-lived change
    (a hot zone, an event) with its dates. TAKP's own values are not stored here: they come from its source code and
    zone table (zones/zem.py).
    """
    zone_short_name = models.CharField(max_length=32, db_index=True,
                                       help_text="The zone's short name, as zone.short_name in the game database.")
    server = models.CharField(max_length=60, help_text='The server or era the value is for, e.g. "P99" or "Live".')
    value = models.DecimalField(max_digits=5, decimal_places=2,
                                help_text='As the zone table writes it: 0.75 is normal, 1.50 twice that.')
    kind = models.CharField(max_length=10, choices=ZEM_KINDS, default='standard')
    expansion = models.SmallIntegerField(
        null=True, blank=True, choices=[(0, 'Classic'), (1, 'Kunark'), (2, 'Velious'), (3, 'Luclin'),
                                        (4, 'Planes of Power')],
        help_text='The era the value is for, if the source ties it to one.')
    start_date = models.DateField(null=True, blank=True, help_text='When the value took effect, if known. '
                                                                   'Required for a short-lived change.')
    end_date = models.DateField(null=True, blank=True, help_text='When it ended, if it did.')
    source = models.TextField(help_text='Where the value comes from: a patch message, a page, a post. Required.')
    source_url = models.URLField(blank=True, max_length=500)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['zone_short_name', 'server', 'start_date', 'id']
        verbose_name = 'Zone experience modifier'

    def __str__(self):
        return f'{self.zone_short_name} on {self.server}: {self.value}'

    def clean(self):
        from django.core.exceptions import ValidationError
        errors = {}
        if not (self.source or '').strip():
            errors['source'] = 'Every value needs its source.'
        if self.kind != 'standard' and not self.start_date:
            errors['start_date'] = 'A short-lived change needs the date it started.'
        if self.start_date and self.end_date and self.end_date < self.start_date:
            errors['end_date'] = 'The end date is before the start date.'
        if errors:
            raise ValidationError(errors)


# -- the TAKP release the game database holds ------------------------------------------------------------------

class GameDataRelease(models.Model):
    """
    A TAKP database release loaded into the game database: `manage.py load_takp_release --apply` records one when it
    has loaded and verified a release, and `manage.py record_takp_release` records one loaded before it did. The
    latest (by loaded_at) is the release the zone pages' downloads name. The game database itself doesn't store it.
    """
    loaded_at = models.DateTimeField(help_text='When the release was loaded into the game database.')
    release_date = models.DateField(null=True, blank=True, help_text="The release's date, from its content dump's "
                                                                     "name (alkabor_<date>.sql).")
    commit = models.CharField(max_length=40, blank=True,
                              help_text='The EQMacEmu/Server commit the release was taken from, if known.')
    sha256 = models.CharField(max_length=64, blank=True, verbose_name='SHA-256',
                              help_text='The SHA-256 checksum of the release file (alkabor_latest.zip).')
    source_url = models.URLField(max_length=500, blank=True, verbose_name='Source URL',
                                 help_text='Where the release file was downloaded from.')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-loaded_at', '-id']
        get_latest_by = 'loaded_at'
        verbose_name = 'Game data release'

    def __str__(self):
        return self.label or f'TAKP release loaded {self.loaded_at:%Y-%m-%d}'

    @property
    def label(self):
        """'TAKP release 2026-11-18, commit 15e39a3', or as much of it as is known."""
        parts = []
        if self.release_date:
            parts.append(f'TAKP release {self.release_date.isoformat()}')
        if self.commit:
            parts.append(f'commit {self.commit}')
        return ', '.join(parts) if parts else ''

    @classmethod
    def latest_recorded(cls):
        """The latest release recorded, or None; None too where the table is missing (migrations not run yet)."""
        from django.db import DatabaseError
        try:
            return cls.objects.order_by('-loaded_at', '-id').first()
        except DatabaseError:
            return None
