from django.contrib import admin

from .models import (Comment, KnownMissingMessage, PatchDateClaim, PatchMessage, PatchSlugRedirect, PatchSource,
                     PatchTag, credited_source_field)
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


class PatchMessageAdmin(admin.ModelAdmin):
    list_display = ("title", "patch_date", "patch_type", "expansion", "markdown_edited", "short_description")
    list_filter = ("patch_type", "expansion", "markdown_edited", "date_basis", CreditedSourceFilter, "patch_year", "tags")
    search_fields = ["title", "slug", "body_plaintext"]
    raw_id_fields = ("variant_of",)
    readonly_fields = ("markdown_edited",)
    filter_horizontal = ("tags",)
    inlines = [PatchSourceInline, PatchDateClaimInline, PatchSlugRedirectInline, QuestPatchHistoryInline, NPCPatchHistoryInline, ItemPatchHistoryInline, SpellPatchHistoryInline, ZonePatchHistoryInline]

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        slug = form.base_fields['slug']
        slug.required = False
        slug.help_text = ('The address: the day and the message\'s number that day, as 1999-04-29-2. Leave it '
                          'empty on a new message to get the day\'s next number. If you change it, the old '
                          'address becomes a redirect here.')
        return form

    def save_model(self, request, obj, form, change):
        if 'body_markdown' in form.changed_data:
            obj.markdown_edited = True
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


class KnownMissingMessageAdmin(admin.ModelAdmin):
    list_display = ('date', 'description', 'source_name', 'translated_from')
    search_fields = ('description', 'source_name', 'note')


admin.site.register(PatchMessage, PatchMessageAdmin)
admin.site.register(KnownMissingMessage, KnownMissingMessageAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(PatchTag, PatchTagAdmin)
