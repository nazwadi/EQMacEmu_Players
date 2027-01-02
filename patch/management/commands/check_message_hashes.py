"""
Management command: check_message_hashes

Recomputes every patch message's published checksum (text_sha256) from its stored header and text, by the rule in
patch/text_hash.py, and reports each message whose stored checksum differs. Read-only by default; it exits with
status 1 when any differs, so it can run from cron or a deploy check.

Usage:
    python manage.py check_message_hashes            # report only; exit 1 on any mismatch
    python manage.py check_message_hashes --update   # also store the recomputed checksums (owner only)

--update is for the owner, after reviewing a correction made where save() doesn't run (a queryset.update(), a
raw SQL fix, a data migration that didn't call mark_text_corrected()). It writes text_sha256 only: the text
itself, text_corrected_at and updated_at are left alone, so date the correction separately if it is one.
"""
from django.core.management.base import BaseCommand, CommandError

from patch.models import PatchMessage
from patch.text_hash import message_sha256


class Command(BaseCommand):
    help = "Check each message's published text checksum against its stored text (read-only unless --update)"

    def add_arguments(self, parser):
        parser.add_argument('--update', action='store_true',
                            help='Store the recomputed checksum on each message that differs (owner only, after '
                                 'reviewing the correction)')

    def handle(self, *args, **options):
        rows = PatchMessage.objects.order_by('patch_date', 'patch_number_this_date').values_list(
            'pk', 'slug', 'header', 'body_plaintext', 'text_sha256')
        checked, mismatched = 0, []
        for pk, slug, header, body, stored in rows.iterator():
            checked += 1
            computed = message_sha256(header, body)
            if computed != stored:
                mismatched.append((pk, slug, stored, computed))
        for pk, slug, stored, computed in mismatched:
            self.stdout.write(f'{slug}: stored {stored or "(none)"}, text gives {computed}')
        if options['update'] and mismatched:
            for pk, slug, stored, computed in mismatched:
                # update(), not save(): only the checksum is written, and no date is touched
                PatchMessage.objects.filter(pk=pk).update(text_sha256=computed)
            self.stdout.write(self.style.WARNING(f'Updated the checksum of {len(mismatched)} message(s).'))
            return
        if mismatched:
            raise CommandError(f'{len(mismatched)} of {checked} message(s) have a checksum that differs from their '
                               f'text. Review them; --update stores the recomputed checksums.', returncode=1)
        self.stdout.write(self.style.SUCCESS(f'All {checked} message checksums match their text.'))
