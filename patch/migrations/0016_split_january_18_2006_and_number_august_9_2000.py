import re

from django.db import migrations

# 1. "January 18, 2006" holds two archive messages: that day's update notes, then (after an end rule and
#    a header box) "Follow-Up to the Tradeskill Vendor Error (January 18, 2006):". The follow-up is cut
#    off here; running import_patches afterwards adds it from the archive as its own message. The
#    Tradeskills tag came only from the follow-up's words, so it goes with it.
# 2. August 9, 2000 has two messages, "2000 08 09 1" (midnight) and "2000 08 09 2" (7:00am), but both
#    were numbered 1 for the day.
JANUARY_18 = 'January 18, 2006'
FOLLOW_UP_BOX = '\n------------------------------\nFollow-Up to the Tradeskill Vendor Error (January 18, 2006):'
END_RULES_RE = re.compile(r'(?:\s*\n[ \t]*\.{10,}[ \t]*)+\s*\Z')
TRADESKILL_RE = re.compile(r'\b(tradeskill|smithing|tailoring|pottery|brewing|fletching|baking|jewelry|research)\b', re.IGNORECASE)


def without_follow_up(text):
    if not text or text.count(FOLLOW_UP_BOX) != 1:
        return text
    return END_RULES_RE.sub('', text[:text.index(FOLLOW_UP_BOX)]).rstrip()


def split_january_18(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    for message in PatchMessage.objects.using(schema_editor.connection.alias).filter(title=JANUARY_18):
        message.body_plaintext = without_follow_up(message.body_plaintext)
        message.body_markdown = without_follow_up(message.body_markdown)
        message.save(update_fields=['body_plaintext', 'body_markdown'])
        if not TRADESKILL_RE.search(message.body_plaintext or ''):
            message.tags.remove(*message.tags.filter(slug='tradeskills'))


def number_august_9(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchMessage.objects.using(schema_editor.connection.alias).filter(
        title='2000 08 09 2', patch_number_this_date=1,
    ).update(patch_number_this_date=2)


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0015_correct_1999_01_20_time'),
    ]

    operations = [
        migrations.RunPython(split_january_18, migrations.RunPython.noop),
        migrations.RunPython(number_august_9, migrations.RunPython.noop),
    ]
