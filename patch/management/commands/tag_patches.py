"""
Management command: tag_patches

Tags every patch message that has no tags yet, from the words in its text (see patch/tagging.py).
Messages that already have tags are left alone, so hand edits in the admin are kept.

Usage:
    python manage.py tag_patches            # tag the untagged messages
    python manage.py tag_patches --dry-run  # report what would be tagged, then roll back
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from patch.models import PatchMessage
from patch.tagging import autotag


class Command(BaseCommand):
    help = 'Tag patch messages that have no tags yet, from the words in their text.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Tag them, report, then roll back.')

    def handle(self, *args, **options):
        with transaction.atomic():
            untagged = list(PatchMessage.objects.filter(tags__isnull=True).only('body_plaintext'))
            links = autotag(untagged)
            still_untagged = PatchMessage.objects.filter(tags__isnull=True).count()
            self.stdout.write(self.style.SUCCESS(
                f'{len(untagged)} untagged messages: added {links} tags; '
                f'{still_untagged} match no tag words and stay untagged.'
            ))
            if options['dry_run']:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('Dry run: rolled back, nothing was saved.'))
