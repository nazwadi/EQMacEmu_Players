from django.contrib import admin
from django.utils.html import format_html

from .models import (GameDataRelease, ZoneChange, ZoneCitation, ZoneExperienceModifier, ZoneFact, ZoneGuide, ZonePage, ZonePatchHistory,
                     ZoneSection)


@admin.register(ZonePage)
class ZonePageAdmin(admin.ModelAdmin):
    """The zone guide's old fixed fields, kept read-only: the pages read ZoneGuide (copied byte for byte)."""
    search_fields = ["id", "short_name"]
    list_display = ["short_name"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Facts each guide is offered, in this order: a suggested one the guide lacks appears as an empty row to fill in
# (left empty, it isn't saved, and an empty fact never shows on the page)
SUGGESTED_FACTS = ('Level of monsters', 'Types of monsters', 'Notable NPCs', 'Unique Items')


class ZoneFactInline(admin.TabularInline):
    model = ZoneFact
    fields = ['order', 'label', 'value', 'source']

    def missing_suggestions(self, obj):
        have = {f.label.strip().lower() for f in obj.facts.all()} if obj else set()
        return [label for label in SUGGESTED_FACTS if label.lower() not in have]

    def get_extra(self, request, obj=None, **kwargs):
        return len(self.missing_suggestions(obj))

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        start = (max((f.order for f in obj.facts.all()), default=0) + 1) if obj else 1
        initial = [{'label': label, 'order': start + i} for i, label in enumerate(self.missing_suggestions(obj))]

        class WithSuggestions(formset):
            def __init__(self, *args, **kw):
                kw.setdefault('initial', initial)
                super().__init__(*args, **kw)
        return WithSuggestions


class ZoneSectionInline(admin.StackedInline):
    model = ZoneSection
    extra = 0
    fields = [('placement', 'order'), 'heading', 'anchor', 'body', 'columns', 'source', 'migrated_from']
    readonly_fields = ['migrated_from']
    show_change_link = True  # its citations are edited on the section's own page


class ZoneChangeInline(admin.TabularInline):
    """Change entries on the guide's page; each one's citations are on its own page (the change link)."""
    model = ZoneChange
    extra = 0
    fields = ['when_date', 'when_expansion', 'summary', 'order', 'citations_count']
    readonly_fields = ['citations_count']
    show_change_link = True

    @admin.display(description='Citations')
    def citations_count(self, obj):
        return obj.citations.count() if obj.pk else ''


class ZoneCitationInline(admin.TabularInline):
    """Citations: a patch message (search by title or slug) or a source written out, with its URL."""
    model = ZoneCitation
    extra = 1
    fields = ['order', 'patch', 'text', 'url']
    autocomplete_fields = ['patch']


@admin.register(ZoneGuide)
class ZoneGuideAdmin(admin.ModelAdmin):
    """A zone's guide: its summary facts and its sections, edited on one page (View on site opens the zone)."""
    list_display = ['short_name', 'sections_count', 'facts_count', 'updated']
    search_fields = ['short_name', 'sections__heading', 'sections__body', 'facts__label']
    inlines = [ZoneFactInline, ZoneSectionInline, ZoneChangeInline]

    @admin.display(description='Sections')
    def sections_count(self, obj):
        return obj.sections.count()

    @admin.display(description='Facts')
    def facts_count(self, obj):
        return obj.facts.count()

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('sections', 'facts').distinct()


@admin.register(ZoneSection)
class ZoneSectionAdmin(admin.ModelAdmin):
    list_display = ['guide', 'placement', 'heading', 'anchor', 'order', 'updated']
    list_filter = ['placement']
    search_fields = ['guide__short_name', 'heading', 'body', 'source']
    list_select_related = ['guide']
    readonly_fields = ['migrated_from', 'page_link']
    autocomplete_fields = ['guide']
    inlines = [ZoneCitationInline]

    @admin.display(description='On the page')
    def page_link(self, obj):
        if not obj.pk:
            return ''
        url = f'{obj.guide.get_absolute_url()}#{obj.anchor}'
        return format_html('<a href="{}">{}</a>', url, url)


@admin.register(ZoneFact)
class ZoneFactAdmin(admin.ModelAdmin):
    list_display = ['guide', 'label', 'order']
    search_fields = ['guide__short_name', 'label', 'value']
    list_select_related = ['guide']
    readonly_fields = ['migrated_from']
    autocomplete_fields = ['guide']


@admin.register(ZoneExperienceModifier)
class ZoneExperienceModifierAdmin(admin.ModelAdmin):
    """Sourced ZEMs of servers other than TAKP (whose values come from its code, zones/zem.py)."""
    list_display = ['zone_short_name', 'server', 'value', 'kind', 'expansion', 'start_date', 'end_date', 'source']
    list_filter = ['server', 'kind']
    search_fields = ['zone_short_name', 'server', 'source', 'notes']


@admin.register(ZonePatchHistory)
class ZonePatchHistoryAdmin(admin.ModelAdmin):
    list_display = ['zone_long_name', 'zone_short_name', 'patch', 'role']
    list_filter = ['role']
    search_fields = ['zone_long_name', 'zone_short_name']
    autocomplete_fields = ['patch']
    ordering = ['patch__patch_date']


@admin.register(ZoneChange)
class ZoneChangeAdmin(admin.ModelAdmin):
    """A change entry under "How this zone changed", with its citations."""
    list_display = ['guide', 'when_date', 'when_expansion', 'summary', 'order']
    list_filter = ['when_expansion']
    search_fields = ['guide__short_name', 'summary', 'citations__text', 'citations__patch__title']
    list_select_related = ['guide']
    autocomplete_fields = ['guide']
    fields = ['guide', ('when_date', 'when_expansion'), 'summary', 'order']
    inlines = [ZoneCitationInline]


@admin.register(GameDataRelease)
class GameDataReleaseAdmin(admin.ModelAdmin):
    """The TAKP releases loaded into the game database (load_takp_release and record_takp_release record them)."""
    list_display = ['loaded_at', 'release_date', 'commit', 'sha256', 'source_url']
