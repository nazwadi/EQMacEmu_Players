"""
Suggest a correction (patch/corrections.py). There is no test database, so nothing here writes to one: saves,
queries and mail are mocked, and users and messages are unsaved model instances.
"""
import datetime
from unittest import mock

from django.contrib import admin, messages
from django.contrib.auth.models import AnonymousUser, User
from django.contrib.messages.storage.cookie import CookieStorage
from django.template import RequestContext, Template
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import resolve, reverse

from patch import corrections
from patch.admin import CorrectionReportAdmin
from patch.corrections import CorrectionForm, is_duplicate, notification, notify_staff, rate_limit_key
from patch.models import CorrectionReport, PatchMessage

SLUG = '2000-04-10-1'
VALID = {'kind': 'date', 'details': 'The forum post is dated April 11.', 'evidence_url': ''}


def patch_message(title='April 10, 2000 Patch'):
    return PatchMessage(pk=3, slug=SLUG, title=title,
                        patch_date=datetime.datetime(2000, 4, 10, tzinfo=datetime.timezone.utc))


def member(pk=7):
    return User(pk=pk, username='tester', email='')


def messages_sent(request):
    return [(m.level, str(m)) for m in request._messages]


class FormTests(SimpleTestCase):
    def test_the_kinds_of_problem(self):
        self.assertEqual([k for k, _ in CorrectionForm().fields['kind'].choices],
                         ['source', 'date', 'topic', 'text', 'other'])

    def test_a_kind_and_details_are_enough(self):
        form = CorrectionForm(data=VALID)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['evidence_url'], '')

    def test_kind_is_required_and_must_be_one_of_the_list(self):
        for kind in ('', 'spam'):
            form = CorrectionForm(data={**VALID, 'kind': kind})
            self.assertFalse(form.is_valid())
            self.assertIn('kind', form.errors)

    def test_details_are_required_and_blank_text_does_not_count(self):
        for details in ('', '   \r\n  '):
            form = CorrectionForm(data={**VALID, 'details': details})
            self.assertFalse(form.is_valid())
            self.assertIn('details', form.errors)

    def test_details_have_a_maximum_length(self):
        limit = CorrectionReport.DETAILS_MAX_LENGTH
        self.assertTrue(CorrectionForm(data={**VALID, 'details': 'x' * limit}).is_valid())
        form = CorrectionForm(data={**VALID, 'details': 'x' * (limit + 1)})
        self.assertFalse(form.is_valid())
        self.assertIn(f'maxlength="{limit}"', str(form['details']))

    def test_evidence_must_be_a_web_address(self):
        for url in ('javascript:alert(1)', 'ftp://example.com/file', 'not a link'):
            form = CorrectionForm(data={**VALID, 'evidence_url': url})
            self.assertFalse(form.is_valid(), url)
            self.assertEqual(form.errors['evidence_url'], ['Enter a web address, such as https://example.com/page.'])

    def test_evidence_without_a_scheme_is_taken_as_https(self):
        form = CorrectionForm(data={**VALID, 'evidence_url': 'web.archive.org/web/2000/example.com/'})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['evidence_url'], 'https://web.archive.org/web/2000/example.com/')

    def test_only_what_the_visitor_says_is_a_field(self):
        self.assertEqual(list(CorrectionForm().fields), ['kind', 'details', 'evidence_url'])

    def test_ids_do_not_clash_with_the_rest_of_the_page(self):
        self.assertEqual(CorrectionForm()['details'].auto_id, 'correction_details')


class UrlTests(SimpleTestCase):
    def test_address(self):
        url = reverse('patch:correction', kwargs={'slug': SLUG})
        self.assertEqual(url, f'/patch/view/{SLUG}/correction/')
        self.assertIs(resolve(url).func, corrections.suggest_correction)

    def test_not_exempt_from_csrf(self):
        self.assertFalse(getattr(corrections.suggest_correction, 'csrf_exempt', False))


class RateLimitTests(SimpleTestCase):
    def test_key_is_the_account(self):
        request = RequestFactory().post('/')
        request.user = member(42)
        self.assertEqual(rate_limit_key(corrections.RATE_GROUP, request), 'user:42')

    def test_a_few_reports_an_hour(self):
        self.assertEqual(corrections.RATE, '5/h')


class DuplicateTests(SimpleTestCase):
    def check(self, recent, details):
        now = datetime.datetime(2026, 12, 29, 12, tzinfo=datetime.timezone.utc)
        user, message = member(), patch_message()
        with mock.patch.object(CorrectionReport.objects, 'filter') as filter_:
            filter_.return_value.values_list.return_value = recent
            result = is_duplicate(user, message, details, now=now)
        filter_.assert_called_once_with(reporter=user, patch_message=message,
                                        created_at__gte=now - datetime.timedelta(hours=1))
        return result

    def test_the_same_details_again_is_a_duplicate(self):
        self.assertTrue(self.check(['Wrong date.', 'Typo in line 2.'], 'Typo in line 2.'))

    def test_the_comparison_is_exact(self):
        self.assertFalse(self.check(['Typo in line 2.'], 'typo in line 2.'))
        self.assertFalse(self.check([], 'Typo in line 2.'))


@override_settings(RATELIMIT_ENABLE=False, GAME_SERVER_TOOLS=frozenset())
class ViewTests(SimpleTestCase):
    """The view called directly. GAME_SERVER_TOOLS is emptied so the page's context processors make no queries."""

    def call(self, method='post', data=None, user=None, found=True, limited=False, duplicate=False):
        request = getattr(RequestFactory(), method)(f'/patch/view/{SLUG}/correction/', data or {})
        request.user = user if user is not None else member()
        request._messages = CookieStorage(request)
        message = patch_message() if found else None
        with mock.patch.object(PatchMessage.objects, 'filter') as filter_, \
                mock.patch.object(corrections, 'is_duplicate', return_value=duplicate), \
                mock.patch.object(CorrectionReport, 'save', autospec=True) as save, \
                mock.patch.object(corrections, 'notify_staff') as notify, \
                mock.patch.object(corrections, 'moved_patch', return_value='moved') as moved, \
                mock.patch('django_ratelimit.decorators.is_ratelimited', return_value=limited):
            filter_.return_value.first.return_value = message
            response = corrections.suggest_correction(request, slug=SLUG)
        return request, response, save, notify, moved

    def test_anonymous_visitors_are_sent_to_log_in(self):
        for method, data in (('get', None), ('post', VALID)):
            _, response, save, _, _ = self.call(method, data, user=AnonymousUser())
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response['Location'], f'{reverse("accounts:login")}?next=/patch/view/{SLUG}/correction/')
            save.assert_not_called()

    def test_a_report_is_saved_and_the_visitor_goes_back_to_the_message(self):
        request, response, save, notify, _ = self.call(data={**VALID, 'evidence_url': 'https://example.com/a'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], f'/patch/view/{SLUG}')
        (report,), _ = save.call_args
        self.assertEqual((report.kind, report.details, report.evidence_url), ('date', VALID['details'],
                                                                              'https://example.com/a'))
        self.assertEqual(report.reporter.pk, 7)
        self.assertEqual(report.patch_message.slug, SLUG)
        self.assertEqual(report.status, 'new')
        notify.assert_called_once_with(report)
        self.assertEqual(messages_sent(request), [(messages.SUCCESS, corrections.SENT)])

    def test_staff_fields_cannot_be_set_by_the_visitor(self):
        _, _, save, _, _ = self.call(data={**VALID, 'status': 'done', 'staff_note': 'x', 'reviewed_by': '1'})
        (report,), _ = save.call_args
        self.assertEqual((report.status, report.staff_note, report.reviewed_by_id), ('new', '', None))

    def test_a_duplicate_is_not_saved_again(self):
        request, response, save, notify, _ = self.call(data=VALID, duplicate=True)
        self.assertEqual(response.status_code, 302)
        save.assert_not_called()
        notify.assert_not_called()
        self.assertEqual(messages_sent(request), [(messages.INFO, corrections.ALREADY_SENT)])

    def test_when_rate_limited_nothing_is_saved_and_the_text_is_kept(self):
        with self.assertLogs('eqmacemu.security', 'WARNING') as logs:
            request, response, save, notify, _ = self.call(data={**VALID, 'details': 'Keep <this> text'},
                                                           limited=True)
        self.assertEqual(logs.output, ['WARNING:eqmacemu.security:RATE_LIMITED_PATCH_CORRECTION user=7'])
        self.assertEqual(response.status_code, 429)
        save.assert_not_called()
        notify.assert_not_called()
        self.assertEqual(messages_sent(request), [(messages.ERROR, corrections.LIMITED)])
        self.assertIn('Keep &lt;this&gt; text</textarea>', response.content.decode())

    def test_errors_are_shown_on_a_page_of_their_own_with_the_text_kept(self):
        _, response, save, _, _ = self.call(data={'kind': '', 'details': 'Some <b>text</b>'})
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        save.assert_not_called()
        self.assertIn('id="correction_kind_error"', html)
        self.assertIn('Some &lt;b&gt;text&lt;/b&gt;</textarea>', html)
        self.assertIn('<meta name="robots" content="noindex">', html)

    def test_get_shows_the_form_open(self):
        _, response, _, _, _ = self.call('get')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'action="/patch/view/{SLUG}/correction/"', html)
        self.assertNotIn('<details', html.split('id="suggest-correction"')[1])

    def test_an_earlier_address_redirects(self):
        _, response, _, _, moved = self.call('get', found=False)
        self.assertEqual(response, 'moved')
        moved.assert_called_once_with(SLUG, 'patch:correction')

    def test_other_methods_are_not_allowed(self):
        request = RequestFactory().put(f'/patch/view/{SLUG}/correction/')
        request.user = member()
        self.assertEqual(corrections.suggest_correction(request, slug=SLUG).status_code, 405)


class PartialTests(SimpleTestCase):
    TEMPLATE = Template('{% load patch_corrections %}{% correction_form message %}')

    def render(self, user, message=None, template=None):
        request = RequestFactory().get(f'/patch/view/{SLUG}')
        request.user = user
        with override_settings(GAME_SERVER_TOOLS=frozenset()):
            return (template or self.TEMPLATE).render(RequestContext(request, {'message': message or patch_message()}))

    def test_anonymous_visitors_are_invited_to_log_in(self):
        html = self.render(AnonymousUser())
        # Logging in returns to the correction form, not the top of the message (round 2, C17)
        self.assertIn(f'<a href="{reverse("accounts:login")}?next=/patch/view/{SLUG}/correction/">Log in</a> to suggest a correction',
                      html)
        self.assertNotIn('<form', html)

    def test_members_get_the_form_folded_away(self):
        html = self.render(member())
        self.assertIn('<details>', html)
        self.assertIn('<summary>Suggest a correction</summary>', html)
        self.assertIn(corrections.INTRO.replace("'", '&#x27;'), html)
        self.assertIn(f'<form method="post" action="/patch/view/{SLUG}/correction/"', html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertEqual(html.count('type="radio" name="kind"'), 5)
        self.assertIn('<label class="correction-label" for="correction_details">Details</label>', html)

    def test_no_promise_about_response_times(self):
        html = self.render(member()).lower()
        for word in ('within', 'hours', 'days', 'soon'):
            self.assertNotIn(word, html)

    def test_the_standalone_page_escapes_the_title(self):
        html = self.render(member(), patch_message('<script>alert(1)</script>'),
                           Template('{% load patch_corrections %}<h1>{{ message.title }}</h1>'
                                    '{% correction_form message page=True %}'))
        self.assertNotIn('<script>alert', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<details', html)

    def test_the_message_page_includes_it(self):
        template = get_template('patch/view_patch_message.html')
        self.assertIn('{% correction_form patch_message %}', template.template.source)


class NotifyTests(SimpleTestCase):
    def report(self):
        report = CorrectionReport(kind='text', details='Line 3 says "teh".\nIt should say "the".',
                                  evidence_url='https://example.com/a')
        report.patch_message = patch_message('A title\nwith a line break')
        report.reporter = member()
        return report

    @override_settings(PATCH_CORRECTIONS_NOTIFY_EMAIL=[])
    def test_no_email_unless_addresses_are_set(self):
        with mock.patch.object(corrections, 'send_mail') as send:
            self.assertFalse(notify_staff(self.report()))
        send.assert_not_called()

    @override_settings(PATCH_CORRECTIONS_NOTIFY_EMAIL='a@example.com, b@example.com', SITE_URL='https://site.test/',
                       SITE_NAME='Test Site')
    def test_email_to_the_addresses_set(self):
        with mock.patch.object(corrections, 'send_mail') as send:
            self.assertTrue(notify_staff(self.report()))
        (subject, body), kwargs = send.call_args
        self.assertEqual(kwargs['recipient_list'], ['a@example.com', 'b@example.com'])
        self.assertEqual(subject, '[Test Site] Correction report: A title with a line break')
        self.assertIn(f'Message: https://site.test/patch/view/{SLUG}', body)
        self.assertIn('Kind: Text error', body)
        self.assertIn('From: tester', body)
        self.assertIn('Line 3 says "teh".\nIt should say "the".', body)

    @override_settings(PATCH_CORRECTIONS_NOTIFY_EMAIL=['a@example.com'])
    def test_a_mail_failure_does_not_fail_the_request(self):
        with mock.patch.object(corrections, 'send_mail', side_effect=OSError('no server')), \
                self.assertLogs('eqmacemu.security', 'ERROR'):
            self.assertFalse(notify_staff(self.report()))

    def test_the_admin_address_is_not_emailed(self):
        _, body = notification(self.report())
        self.assertNotIn(reverse('admin:index'), body)


class AdminTests(SimpleTestCase):
    def setUp(self):
        self.model_admin = CorrectionReportAdmin(CorrectionReport, admin.site)
        self.request = RequestFactory().post('/')
        self.request.user = member(1)

    def test_registered(self):
        self.assertIsInstance(admin.site._registry[CorrectionReport], CorrectionReportAdmin)

    def test_reports_are_not_added_in_the_admin(self):
        self.assertFalse(self.model_admin.has_add_permission(self.request))

    def test_what_the_visitor_sent_is_read_only(self):
        for field in ('kind', 'details', 'evidence_link', 'reporter', 'created_at', 'reviewed_by', 'reviewed_at'):
            self.assertIn(field, self.model_admin.readonly_fields)
        self.assertNotIn('status', self.model_admin.readonly_fields)
        self.assertNotIn('staff_note', self.model_admin.readonly_fields)

    def test_queue_filters(self):
        self.assertEqual(self.model_admin.list_filter[:2], ('status', 'kind'))

    def test_actions_set_the_status_and_who_reviewed_it(self):
        for action, status in (('mark_accepted', 'accepted'), ('mark_rejected', 'rejected'), ('mark_done', 'done')):
            queryset = mock.Mock()
            queryset.update.return_value = 2
            with mock.patch.object(self.model_admin, 'message_user') as message_user:
                getattr(self.model_admin, action)(self.request, queryset)
            kwargs = queryset.update.call_args.kwargs
            self.assertEqual(kwargs['status'], status)
            self.assertIs(kwargs['reviewed_by'], self.request.user)
            self.assertIsNotNone(kwargs['reviewed_at'])
            message_user.assert_called_once_with(self.request, f'Marked 2 reports {status}.')

    def test_changing_the_status_records_the_review(self):
        report = CorrectionReport(status='accepted')
        for changed, reviewed in ((['status'], True), (['staff_note'], False)):
            report.reviewed_by = None
            with mock.patch('django.contrib.admin.ModelAdmin.save_model'):
                self.model_admin.save_model(self.request, report, mock.Mock(changed_data=changed), True)
            self.assertEqual(report.reviewed_by is not None, reviewed)

    def test_links_are_escaped(self):
        report = CorrectionReport(evidence_url='https://example.com/?a=<b>')
        report.patch_message = patch_message('<i>Title</i>')
        html = self.model_admin.message_links(report)
        self.assertIn('&lt;i&gt;Title&lt;/i&gt;', html)
        self.assertIn(f'href="/patch/view/{SLUG}"', html)
        self.assertIn(reverse('admin:patch_patchmessage_change', args=[3]), html)
        self.assertNotIn('<b>', self.model_admin.evidence_link(report))


class CorrectionRateForTests(SimpleTestCase):
    """Staff can give one account a different number of reports an hour."""

    def _rate(self, per_hour):
        from unittest import mock
        from django.test import RequestFactory
        from patch import corrections
        request = RequestFactory().post('/x')
        request.user = mock.Mock(pk=7)
        with mock.patch.object(corrections.CorrectionRateLimit.objects, 'filter') as filt:
            filt.return_value.values_list.return_value.first.return_value = per_hour
            rate = corrections.rate_for('patch.correction', request)
            filt.assert_called_once_with(user_id=7)
        return rate

    def test_default_rate(self):
        self.assertEqual(self._rate(None), '5/h')

    def test_staff_set_rate(self):
        self.assertEqual(self._rate(50), '50/h')
        self.assertEqual(self._rate(0), '0/h')
