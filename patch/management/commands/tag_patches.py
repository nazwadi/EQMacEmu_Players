"""
Management command: tag_patches

Tags every patch history message (patch, hotfix or change notice) that has no tags yet, from the words in its
text (see patch/tagging.py). Messages that already have tags are left alone, so hand edits in the admin are kept,
and context (news, press releases and developer posts) is never tagged.

Usage:
    python manage.py tag_patches            # tag the untagged messages
    python manage.py tag_patches --dry-run  # report what would be tagged, then roll back
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from patch.models import PatchMessage
from patch.tagging import autotag


class Command(BaseCommand):
    help = 'Tag patch history messages that have no tags yet, from the words in their text (never context).'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Tag them, report, then roll back.')

    def handle(self, *args, **options):
        with transaction.atomic():
            untagged = list(PatchMessage.objects.patch_history().filter(tags__isnull=True)
                            .only('body_plaintext', 'patch_type'))
            links = autotag(untagged)
            still_untagged = PatchMessage.objects.patch_history().filter(tags__isnull=True).count()
            self.stdout.write(self.style.SUCCESS(
                f'{len(untagged)} untagged patch history messages: added {links} tags; '
                f'{still_untagged} match no tag words and stay untagged.'
            ))
            if options['dry_run']:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('Dry run: rolled back, nothing was saved.'))
