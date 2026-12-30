from django import template

from patch.corrections import INTRO, CorrectionForm

register = template.Library()


@register.inclusion_tag('patch/includes/correction_form.html', takes_context=True)
def correction_form(context, patch_message, form=None, page=False):
    """
    The "Suggest a correction" form for a message, or a line inviting an anonymous visitor to log in.
    On the message's page it is folded away in a <details>; page=True shows it open, on a page of its own.
    """
    request = context.get('request')
    user = getattr(request, 'user', None) or context.get('user')
    return {
        'patch_message': patch_message,
        'form': form if form is not None else CorrectionForm(),
        'user': user,
        'csrf_token': context.get('csrf_token'),
        'page': page,
        'intro': INTRO,
    }
