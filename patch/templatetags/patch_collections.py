"""What collection a message is in, for templates: {{ m.patch_type|is_context }}, {{ m.patch_type|collection_type }}."""
from django import template

from patch.models import CONTEXT, COLLECTION_LABELS, PATCH_TYPE_LABELS, collection_of

register = template.Library()


@register.filter
def is_context(patch_type) -> bool:
    """Whether a message of this type is context (news, press release or developer post)."""
    return collection_of(patch_type) == CONTEXT


@register.filter
def collection_type(patch_type) -> str:
    """'Patch history · Hotfix', 'Context · Developer post' and so on."""
    return f'{COLLECTION_LABELS[collection_of(patch_type)]} · {PATCH_TYPE_LABELS.get(patch_type, patch_type)}'


@register.filter
def context_label(patch_type) -> str:
    """'Context · News' for a context type; '' for patch history, which is the default and isn't marked."""
    return collection_type(patch_type) if is_context(patch_type) else ''
