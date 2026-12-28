from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0018_tag_fix_and_correct_as_bug_fixes'),
    ]

    operations = [
        migrations.AddField(
            model_name='patchmessage',
            name='header',
            field=models.CharField(blank=True, default='', max_length=255,
                                   help_text="The message's header line as written, which may give a different "
                                             "date or format than the title"),
        ),
    ]
