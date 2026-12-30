"""
Suggest a correction: logged-in visitors report a mistake in a patch message for staff to review.

Reports are never shown on the site. Staff work through them in the admin (Patch > Correction reports), the
way comments are held for approval. Each visitor may send a few reports an hour (django_ratelimit, keyed on the
account), and sending the same report about the same message twice in a short time saves it only once.

If PATCH_CORRECTIONS_NOTIFY_EMAIL lists any addresses, each new report is also emailed to them.
"""
import logging
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.core.validators import URLValidator
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

from .models import CorrectionRateLimit, CorrectionReport, PatchMessage
from .views import moved_patch

logger = logging.getLogger('eqmacemu.security')

RATE = '5/h'  # reports per account, unless staff set another number for it (CorrectionRateLimit)
RATE_GROUP = 'patch.correction'
DUPLICATE_WINDOW = timedelta(hours=1)

INTRO = "Spotted a mistake? Tell us what's wrong and, if you can, link to where you found the correct information."
SENT = 'Thank you. Your report has been sent to the site staff.'
ALREADY_SENT = 'You have already sent this report. Thank you.'
LIMITED = ("You have sent several reports in the last hour. Please wait a while before sending another; "
           "your text is still in the form below.")


def rate_for(group, request):
    """The account's reports an hour: the number staff set for it, or RATE."""
    per_hour = (CorrectionRateLimit.objects.filter(user_id=request.user.pk)
                .values_list('reports_per_hour', flat=True).first())
    return f'{per_hour}/h' if per_hour is not None else RATE


def rate_limit_key(group, request):
    """Reports are counted per account (the view is for logged-in visitors only)."""
    return f'user:{request.user.pk}'


class WebURLField(forms.URLField):
    """A URL field that takes only web addresses (http or https)."""
    INVALID = 'Enter a web address, such as https://example.com/page.'
    default_error_messages = {'invalid': INVALID}
    default_validators = [URLValidator(schemes=['http', 'https'], message=INVALID)]


class CorrectionForm(forms.ModelForm):
    kind = forms.ChoiceField(choices=CorrectionReport.KIND_CHOICES, label="What's wrong?",
                             widget=forms.RadioSelect(attrs={'class': 'form-check-input'}))
    evidence_url = WebURLField(
        required=False, max_length=500, assume_scheme='https', label='Link to evidence (optional)',
        help_text='A page or file with the correct information, such as an archived copy of the message.',
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://'}),
    )

    class Meta:
        model = CorrectionReport
        fields = ('kind', 'details', 'evidence_url')
        labels = {'details': 'Details'}
        help_texts = {'details': f'Plain text, up to {CorrectionReport.DETAILS_MAX_LENGTH} characters.'}
        widgets = {'details': forms.Textarea(attrs={'class': 'form-control', 'rows': 5})}

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('auto_id', 'correction_%s')  # ids that can't clash with the rest of the message's page
        super().__init__(*args, **kwargs)


def is_duplicate(user, patch_message, details, now=None):
    """Whether this account sent the same details about this message within DUPLICATE_WINDOW."""
    since = (now or timezone.now()) - DUPLICATE_WINDOW
    recent = CorrectionReport.objects.filter(reporter=user, patch_message=patch_message, created_at__gte=since)
    # Compared here rather than in SQL, where MariaDB's collation would ignore case and trailing spaces
    return details in recent.values_list('details', flat=True)


def _one_line(text):
    return ' '.join(str(text).split())


def notification(report):
    """The email about a new report, as (subject, body)."""
    message = report.patch_message
    page = settings.SITE_URL.rstrip('/') + message.get_absolute_url()
    subject = _one_line(f'[{settings.SITE_NAME}] Correction report: {message.title}')
    body = '\n'.join([
        f'A visitor reported a mistake in "{message.title}".',
        '',
        f'Kind: {report.get_kind_display()}',
        f'From: {report.reporter.get_username() if report.reporter else "(unknown)"}',
        f'Message: {page}',
        f'Evidence: {report.evidence_url or "(none given)"}',
        '',
        'Details:',
        report.details,
        '',
        'Review it in the admin, under Patch > Correction reports.',
    ])
    return subject, body


def notify_staff(report):
    """Email the report to PATCH_CORRECTIONS_NOTIFY_EMAIL, if any addresses are set. Returns whether it sent."""
    recipients = getattr(settings, 'PATCH_CORRECTIONS_NOTIFY_EMAIL', None) or []
    if isinstance(recipients, str):
        recipients = [a.strip() for a in recipients.split(',') if a.strip()]
    if not recipients:
        return False
    subject, body = notification(report)
    try:
        send_mail(subject, body, from_email=None, recipient_list=list(recipients))
    except Exception:  # the report is saved; a mail problem shouldn't fail the visitor's request
        logger.exception('PATCH_CORRECTION_EMAIL_FAILED report=%s', report.pk)
        return False
    return True


def _page(request, patch_message, form, status=200):
    return render(request, 'patch/correction.html', {'patch_message': patch_message, 'form': form}, status=status)


@login_required(login_url='accounts:login')
@require_http_methods(['GET', 'POST'])
@ratelimit(group=RATE_GROUP, key=rate_limit_key, rate=rate_for, method='POST', block=False)
def suggest_correction(request, slug: str):
    """
    The correction form for one message. A report sent from the message's page is posted here; once saved,
    the visitor goes back to the message. If the form has errors, or the visitor has sent too many reports,
    it is shown again on a page of its own, with what they wrote kept.
    """
    patch_message = PatchMessage.objects.filter(slug=slug).first()
    if patch_message is None:
        return moved_patch(slug, 'patch:correction')

    if request.method != 'POST':
        return _page(request, patch_message, CorrectionForm())

    form = CorrectionForm(data=request.POST)
    if getattr(request, 'limited', False):
        logger.warning('RATE_LIMITED_PATCH_CORRECTION user=%s', request.user.pk)
        messages.error(request, LIMITED)
        return _page(request, patch_message, form, status=429)
    if not form.is_valid():
        return _page(request, patch_message, form)

    if is_duplicate(request.user, patch_message, form.cleaned_data['details']):
        messages.info(request, ALREADY_SENT)
        return redirect(patch_message)
    report = form.save(commit=False)
    report.patch_message = patch_message
    report.reporter = request.user
    report.save()
    notify_staff(report)
    messages.success(request, SENT)
    return redirect(patch_message)
