"""
Tag messages that say "fix" or "correct" as Bug Fixes.

The Bug Fixes rule was written as fixed? and corrected?, which match "fixe"/"fixed" and "correcte"/"corrected"
but not "fix" or "correct". The rule in patch/tagging.py is corrected; this adds the tag to the messages already
on the site that the corrected rule matches.

Only messages the first rule did not match are tagged, so a Bug Fixes tag an admin removed from a message the
first rule had tagged stays removed. Tags are only added; reversing this migration changes nothing.
"""
import re

from django.db import migrations, transaction

OLD_BUGFIX = re.compile(r'\b(bug|fixed?|corrected?|crash)\b', re.IGNORECASE)
NEW_BUGFIX = re.compile(r'\b(bug|fix|fixed|correct|corrected|crash)\b', re.IGNORECASE)


def tag_fix_and_correct(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchTag = apps.get_model('patch', 'PatchTag')
    with transaction.atomic():
        bugfix, _ = PatchTag.objects.get_or_create(slug='bugfix', defaults={'name': 'Bug Fixes'})
        tagged = set(bugfix.patches.values_list('id', flat=True))
        for message in PatchMessage.objects.only('id', 'body_plaintext'):
            text = message.body_plaintext or ''
            if message.id not in tagged and NEW_BUGFIX.search(text) and not OLD_BUGFIX.search(text):
                message.tags.add(bugfix)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0017_repair_misdecoded_punctuation'),
    ]

    operations = [
        migrations.RunPython(tag_fix_and_correct, migrations.RunPython.noop),
    ]
