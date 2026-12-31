"""
System checks of the archive's data. They read the database, so like Django's own database checks they run
only when asked: manage.py check --database default.
"""
from django.core.checks import Tags, Warning, register
from django.db import DatabaseError


@register(Tags.database)
def check_source_pages(app_configs=None, databases=None, **kwargs):
    """A warning for each source credited on a listed message with no SourceProfile, so no page of its own."""
    if not databases or 'default' not in databases:
        return []
    from .listing import sources_without_pages
    try:
        names = sources_without_pages()
    except DatabaseError:  # not migrated yet: nothing to check
        return []
    return [Warning(f'The source "{name}" is credited on patch messages but has no source profile, so it has no '
                    f'page at /patch/source/<key>/; links to it go to the search filter instead.',
                    hint='Add a source profile of exactly this name in the admin (Patch > Source profiles).',
                    obj=name, id='patch.W001')
            for name in names]


def mismatched_versions() -> list:
    """(slug, its version's slug) for each message linked as another version of one in the other collection."""
    from .models import PatchMessage, collection_of
    return [(slug, main_slug) for slug, patch_type, main_slug, main_type
            in PatchMessage.objects.filter(variant_of__isnull=False)
            .values_list('slug', 'patch_type', 'variant_of__slug', 'variant_of__patch_type').order_by('slug')
            if collection_of(patch_type) != collection_of(main_type)]


HISTORY_RELATIONS = ['item_history', 'npc_history', 'spell_history', 'zone_history', 'quest_history']


def context_with_history() -> list:
    """The slugs of context messages an item's, NPC's, spell's, zone's or quest's patch history names."""
    from .models import PatchMessage
    slugs = set()
    for name in HISTORY_RELATIONS:
        slugs.update(PatchMessage.objects.context().filter(**{f'{name}__isnull': False})
                     .values_list('slug', flat=True))
    return sorted(slugs)


@register(Tags.database)
def check_collections(app_configs=None, databases=None, **kwargs):
    """
    A warning for each message whose versions are in the other collection, and each context message (news, press
    release or developer post) that an item's, NPC's, spell's, zone's or quest's patch history names.
    """
    if not databases or 'default' not in databases:
        return []
    try:
        versions, history = mismatched_versions(), context_with_history()
    except DatabaseError:  # not migrated yet: nothing to check
        return []
    return [Warning(f'{slug} is another version of {main}, but they are in different collections (patch history '
                    f'and context).', hint='Give them types of the same collection, or unlink them.',
                    obj=slug, id='patch.W002')
            for slug, main in versions] + \
           [Warning(f'{slug} is context, but patch history (an item, NPC, spell, zone or quest) names it.',
                    hint='Change its type to patch, hotfix or change notice if it states a change, or remove the '
                         'links.', obj=slug, id='patch.W003')
            for slug in history]


@register(Tags.database)
def check_line_notes(app_configs=None, databases=None, **kwargs):
    """A warning for each note about lines whose lines no longer hold its words, as after a text correction."""
    if not databases or 'default' not in databases:
        return []
    from .models import PatchLineNote
    try:
        notes = list(PatchLineNote.objects.select_related('patch_message', 'source'))
    except DatabaseError:  # not migrated yet: nothing to check
        return []
    return [Warning(f'{note}: {note.problem()}.', hint='Correct its lines or words in the admin, or delete it.',
                    obj=note.patch_message.slug, id='patch.W004')
            for note in notes if note.problem()]


@register(Tags.database)
def check_references(app_configs=None, databases=None, **kwargs):
    """A warning for each reference between messages whose lines no longer hold its words."""
    if not databases or 'default' not in databases:
        return []
    from .models import PatchReference
    try:
        references = list(PatchReference.objects.select_related('from_message', 'to_message'))
    except DatabaseError:  # not migrated yet: nothing to check
        return []
    return [Warning(f'{ref}: {ref.problem()}.', hint='Correct its lines or words in the admin, or delete it.',
                    obj=ref.from_message.slug, id='patch.W005')
            for ref in references if ref.problem()]
