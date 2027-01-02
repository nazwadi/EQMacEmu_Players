from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.text import Truncator

from .models import (COLLECTION_CHOICES, COLLECTION_TYPES, CONTEXT, Comment, CorrectionRateLimit, CorrectionReport,
                     KnownMissingMessage, PatchDateClaim, PatchMessage, PatchSlugRedirect, PatchSource, PatchTag,
                     PathRedirect, PatchLineNote, PatchReference, MessageImport, SourceArtifact, SourceProfile,
                     credited_source_field)
from .utils import next_date_slug, patch_day
from quests.models import QuestPatchHistory
from npcs.models import NPCPatchHistory
from items.models import ItemPatchHistory
from spells.models import SpellPatchHistory
from zones.models import ZonePatchHistory


class PatchTagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class QuestPatchHistoryInline(admin.TabularInline):
    model = QuestPatchHistory
    extra = 0
    fields = ('quest', 'role', 'notes')
    autocomplete_fields = ['quest']
    verbose_name = "Quest"
    verbose_name_plural = "Quests"


class NPCPatchHistoryInline(admin.TabularInline):
    model = NPCPatchHistory
    extra = 0
    fields = ('npc_id', 'npc_name', 'role', 'notes')
    verbose_name = "NPC"
    verbose_name_plural = "NPCs"


class ItemPatchHistoryInline(admin.TabularInline):
    model = ItemPatchHistory
    extra = 0
    fields = ('item_id', 'item_name', 'role', 'notes')
    verbose_name = "Item"
    verbose_name_plural = "Items"


class SpellPatchHistoryInline(admin.TabularInline):
    model = SpellPatchHistory
    extra = 0
    fields = ('spell_id', 'spell_name', 'role', 'notes')
    verbose_name = "Spell"
    verbose_name_plural = "Spells"


class ZonePatchHistoryInline(admin.TabularInline):
    model = ZonePatchHistory
    extra = 0
    fields = ('zone_short_name', 'zone_long_name', 'role', 'notes')
    verbose_name = "Zone"
    verbose_name_plural = "Zones"


class PatchSlugRedirectInline(admin.TabularInline):
    model = PatchSlugRedirect
    extra = 0
    verbose_name = "earlier address"
    verbose_name_plural = "Earlier addresses (redirect here)"


class PatchDateClaimInline(admin.TabularInline):
    model = PatchDateClaim
    extra = 0
    fields = ('claimed_date', 'source_name', 'source_url', 'note')


class PatchSourceInline(admin.TabularInline):
    model = PatchSource
    extra = 0
    fields = ('position', 'name', 'url', 'translated_from', 'posted', 'note')
    verbose_name = 'source'
    verbose_name_plural = 'Sources (the first is credited: put the earliest copy found first)'


class PatchLineNoteInline(admin.TabularInline):
    model = PatchLineNote
    extra = 0
    fields = ('first_line', 'last_line', 'quote', 'source')
    verbose_name = 'note about lines'
    verbose_name_plural = "Notes about lines (the note is the source's, or the message's notes if no source is chosen)"

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Only this message's sources
        if db_field.name == 'source':
            object_id = request.resolver_match.kwargs.get('object_id')
            kwargs['queryset'] = PatchSource.objects.filter(patch_message_id=object_id) if object_id \
                else PatchSource.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class PatchReferenceInline(admin.TabularInline):
    model = PatchReference
    fk_name = 'from_message'
    extra = 0
    fields = ('first_line', 'last_line', 'quote', 'to_message')
    raw_id_fields = ('to_message',)
    verbose_name = 'reference to another message'
    verbose_name_plural = 'References to other messages (the lines whose words refer to it, and the words)'


class CreditedSourceFilter(admin.SimpleListFilter):
    """Filter by the source credited, or show only messages with no source yet."""
    title = 'source'
    parameter_name = 'credited_source'
    NONE = '__none__'

    def lookups(self, request, model_admin):
        names = (PatchMessage.objects.annotate(credited=credited_source_field('name'))
                 .exclude(credited__isnull=True).values_list('credited', flat=True).distinct().order_by('credited'))
        return [(self.NONE, 'No source yet')] + [(name, name) for name in names]

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset
        queryset = queryset.annotate(credited=credited_source_field('name'))
        if value == self.NONE:
            return queryset.filter(credited__isnull=True)
        return queryset.filter(credited=value)


class CollectionFilter(admin.SimpleListFilter):
    """Filter by collection: patch history (patches, hotfixes, change notices) or context (the rest)."""
    title = 'collection'
    parameter_name = 'collection'

    def lookups(self, request, model_admin):
        return COLLECTION_CHOICES

    def queryset(self, request, queryset):
        if self.value() in COLLECTION_TYPES:
            return queryset.filter(patch_type__in=COLLECTION_TYPES[self.value()])
        return queryset


# The inlines linking items, NPCs, spells, zones and quests to a message: for patch history only
HISTORY_INLINES = [QuestPatchHistoryInline, NPCPatchHistoryInline, ItemPatchHistoryInline, SpellPatchHistoryInline,
                   ZonePatchHistoryInline]


class PatchMessageAdmin(admin.ModelAdmin):
    list_display = ("title", "patch_date", "patch_type", "expansion", "short_description")
    list_filter = (CollectionFilter, "patch_type", "expansion", "date_basis", CreditedSourceFilter,
                   "patch_year", "tags")
    search_fields = ["title", "slug", "body_plaintext"]
    raw_id_fields = ("variant_of",)
    readonly_fields = ("created_at", "updated_at", "text_corrected_at", "text_sha256")
    # body_markdown and markdown_edited are a retired copy of the text the site never shows: not edited here
    exclude = ("body_markdown", "markdown_edited")
    filter_horizontal = ("tags",)
    inlines = [PatchSourceInline, PatchLineNoteInline, PatchReferenceInline, PatchDateClaimInline,
               PatchSlugRedirectInline, *HISTORY_INLINES]

    def get_inlines(self, request, obj):
        # A context message names no item's, NPC's, spell's, zone's or quest's history (those are patch history),
        # unless it already does, which the database check reports
        if obj is not None and obj.collection == CONTEXT and not any(
                inline.model.objects.filter(patch=obj).exists() for inline in HISTORY_INLINES):
            return [inline for inline in self.inlines if inline not in HISTORY_INLINES]
        return self.inlines

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # The header and text are saved as typed, with no space stripped from their ends: a stripped end would
        # change the published checksum (patch/text_hash.py) when nothing was corrected. Line endings the
        # browser changes (it sends CR LF) don't change the checksum.
        for name in ('header', 'body_plaintext'):
            if name in form.base_fields:
                form.base_fields[name].strip = False
        slug = form.base_fields['slug']
        slug.required = False
        slug.help_text = ('The address: the day and the message\'s number that day, as 1999-04-29-2. Leave it '
                          'empty on a new message to get the day\'s next number. If you change it, the old '
                          'address becomes a redirect here.')
        return form

    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug, obj.patch_number_this_date = next_date_slug(patch_day(obj.patch_date))
        old_slug = form.initial.get('slug') if change else None
        super().save_model(request, obj, form, change)
        if old_slug and old_slug != obj.slug:
            PatchSlugRedirect.objects.get_or_create(old_slug=old_slug, defaults={'patch_message': obj})


class CommentAdmin(admin.ModelAdmin):
    list_display = ('username', 'body', 'patch_message', 'created_on', 'active')
    list_filter = ('active', 'created_on')
    search_fields = ('username', 'body')
    actions = ['approve_comments']

    @staticmethod
    def approve_comments(self, request, queryset):
        queryset.update(active=True)


class CorrectionReportAdmin(admin.ModelAdmin):
    """The queue of visitors' correction reports. What the visitor sent can't be changed here; staff set the
    status and a note, and who reviewed it and when are recorded."""
    list_display = ('created_at', 'status', 'kind', 'message_links', 'reporter', 'short_details', 'evidence_link')
    list_display_links = ('created_at',)
    list_filter = ('status', 'kind', 'created_at')
    search_fields = ('details', 'staff_note', 'evidence_url', 'patch_message__title', 'patch_message__slug',
                     'reporter__username')
    list_select_related = ('patch_message', 'reporter')
    date_hierarchy = 'created_at'
    fields = ('message_links', 'kind', 'details', 'evidence_link', 'reporter', 'created_at',
              'status', 'staff_note', 'reviewed_by', 'reviewed_at')
    readonly_fields = ('message_links', 'kind', 'details', 'evidence_link', 'reporter', 'created_at',
                       'reviewed_by', 'reviewed_at')
    actions = ['mark_accepted', 'mark_rejected', 'mark_done']

    def has_add_permission(self, request):
        return False  # reports come from the message pages

    @admin.display(description='message', ordering='patch_message__patch_date')
    def message_links(self, obj):
        message = obj.patch_message
        return format_html('{} (<a href="{}" target="_blank" rel="noopener">page</a>, <a href="{}">edit</a>)',
                           message.title, message.get_absolute_url(),
                           reverse('admin:patch_patchmessage_change', args=[message.pk]))

    @admin.display(description='details')
    def short_details(self, obj):
        return Truncator(obj.details).chars(80)

    @admin.display(description='evidence')
    def evidence_link(self, obj):
        if not obj.evidence_url:
            return '-'
        return format_html('<a href="{}" target="_blank" rel="nofollow noopener noreferrer">{}</a>',
                           obj.evidence_url, Truncator(obj.evidence_url).chars(60))

    def save_model(self, request, obj, form, change):
        if 'status' in form.changed_data:
            obj.reviewed_by, obj.reviewed_at = request.user, timezone.now()
        super().save_model(request, obj, form, change)

    def _mark(self, request, queryset, status):
        count = queryset.update(status=status, reviewed_by=request.user, reviewed_at=timezone.now())
        label = dict(CorrectionReport.STATUS_CHOICES)[status].lower()
        self.message_user(request, f'Marked {count} report{"" if count == 1 else "s"} {label}.')

    @admin.action(description='Mark the selected reports accepted')
    def mark_accepted(self, request, queryset):
        self._mark(request, queryset, 'accepted')

    @admin.action(description='Mark the selected reports rejected')
    def mark_rejected(self, request, queryset):
        self._mark(request, queryset, 'rejected')

    @admin.action(description='Mark the selected reports done')
    def mark_done(self, request, queryset):
        self._mark(request, queryset, 'done')


class KnownMissingMessageAdmin(admin.ModelAdmin):
    list_display = ('date', 'description', 'patch_type', 'source_name', 'translated_from')
    list_filter = ('patch_type',)
    search_fields = ('description', 'source_name', 'note')


admin.site.register(PatchMessage, PatchMessageAdmin)
admin.site.register(KnownMissingMessage, KnownMissingMessageAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(CorrectionReport, CorrectionReportAdmin)
admin.site.register(PatchTag, PatchTagAdmin)


@admin.register(CorrectionRateLimit)
class CorrectionRateLimitAdmin(admin.ModelAdmin):
    """Let a trusted account send more correction reports an hour than the usual 5."""
    list_display = ('user', 'reports_per_hour', 'note')
    search_fields = ('user__username', 'note')
    autocomplete_fields = ('user',)


@admin.register(SourceProfile)
class SourceProfileAdmin(admin.ModelAdmin):
    """The descriptions shown in the coverage page's sources table, and each source page's key."""
    list_display = ('name', 'key', 'description', 'home_url')
    search_fields = ('name', 'key', 'description')

    def get_readonly_fields(self, request, obj=None):
        # A source page's address is set once, when the profile is added (blank: made from the name)
        return ('key',) if obj is not None and obj.pk else ()


@admin.register(PathRedirect)
class PathRedirectAdmin(admin.ModelAdmin):
    """Moved addresses: a 404 for old_path redirects to new_path. Patch message slugs use earlier addresses."""
    list_display = ('old_path', 'new_path', 'permanent', 'note')
    list_filter = ('permanent',)
    search_fields = ('old_path', 'new_path', 'note')


class MessageImportInline(admin.TabularInline):
    model = MessageImport
    extra = 0
    fields = ('patch_message', 'imported_at')
    readonly_fields = ('patch_message', 'imported_at')
    can_delete = False
    verbose_name = 'message imported from this file'
    verbose_name_plural = 'Messages imported from this file'

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(SourceArtifact)
class SourceArtifactAdmin(admin.ModelAdmin):
    """
    Files anyone can fetch from a pinned public address. They come only from register_artifacts and import_patches,
    from the fetched bytes, so what was fetched can't be edited here; staff publish them, and set the source,
    note and the message sources they support.
    """
    list_display = ('label', 'kind', 'short_sha256', 'size', 'dated', 'source', 'published')
    list_filter = ('published', 'kind', 'source')
    search_fields = ('sha256', 'fetch_url', 'path', 'original_url', 'note')
    readonly_fields = ('sha256', 'size', 'kind', 'fetch_url', 'repository', 'commit', 'path', 'original_url',
                       'timestamp', 'also_at', 'dated', 'registered_at', 'page_link')
    fields = ('page_link', 'published', 'sha256', 'size', 'kind', 'fetch_url', 'also_at', 'repository', 'commit',
              'path', 'original_url', 'timestamp', 'dated', 'source', 'note', 'copies', 'registered_at')
    raw_id_fields = ('copies',)
    inlines = [MessageImportInline]
    actions = ['publish', 'make_private']

    def has_add_permission(self, request):
        return False  # registered from the fetched bytes, with manage.py register_artifacts

    @admin.display(description='SHA-256')
    def short_sha256(self, obj):
        return obj.sha256[:12]

    @admin.display(description='page')
    def page_link(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.get_absolute_url(),
                           obj.get_absolute_url())

    @admin.action(description='Publish the selected files (shown to everyone)')
    def publish(self, request, queryset):
        count = queryset.update(published=True)
        self.message_user(request, f'Published {count} file{"" if count == 1 else "s"}.')

    @admin.action(description='Make the selected files private (staff only)')
    def make_private(self, request, queryset):
        count = queryset.update(published=False)
        self.message_user(request, f'Made {count} file{"" if count == 1 else "s"} private.')
