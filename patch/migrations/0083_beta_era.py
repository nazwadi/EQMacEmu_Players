"""
Label the 69 messages from before EverQuest's launch on March 16, 1999 as the beta's (Beta), not Classic. Only the
era label changes. Which beta phase each falls in is worked out from its date (BETA_PHASES in patch/models.py).

Only messages still labelled Classic are changed. Undoing this labels them Classic again.
"""
import datetime

from django.db import migrations, models

LAUNCH = datetime.datetime(1999, 3, 16, tzinfo=datetime.timezone.utc)


def label_beta(apps, schema_editor):
    apps.get_model('patch', 'PatchMessage').objects.filter(patch_date__lt=LAUNCH, expansion='classic').update(
        expansion='beta')


def label_classic(apps, schema_editor):
    apps.get_model('patch', 'PatchMessage').objects.filter(patch_date__lt=LAUNCH, expansion='beta').update(
        expansion='classic')


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0082_store_header_times'),
    ]

    operations = [
        migrations.AlterField(
            model_name='patchmessage',
            name='expansion',
            field=models.CharField(blank=True, choices=[('beta', 'Beta'), ('classic', 'Classic'), ('kunark', 'Ruins of Kunark'), ('velious', 'Scars of Velious'), ('luclin', 'Shadows of Luclin'), ('pop', 'Planes of Power'), ('ykesha', 'Legacy of Ykesha'), ('ldon', 'Lost Dungeons of Norrath'), ('gates', 'Gates of Discord'), ('omens', 'Omens of War'), ('dragons', 'Dragons of Norrath'), ('dod', 'Depths of Darkhollow'), ('por', 'Prophecy of Ro'), ('tss', "The Serpent's Spine"), ('tbs', 'The Buried Sea'), ('sof', 'Secrets of Faydwer'), ('sod', 'Seeds of Destruction'), ('underfoot', 'Underfoot'), ('hot', 'House of Thule'), ('voa', 'Veil of Alaris'), ('rof', 'Rain of Fear'), ('cotf', 'Call of the Forsaken'), ('tds', 'The Darkened Sea'), ('tbm', 'The Broken Mirror'), ('eok', 'Empires of Kunark'), ('ros', 'Ring of Scale'), ('tbl', 'The Burning Lands'), ('tov', 'Torment of Velious'), ('cov', 'Claws of Veeshan'), ('tol', 'Terror of Luclin'), ('nos', 'Night of Shadows'), ('ls', "Laurion's Song"), ('tob', 'The Outer Brood'), ('sor', 'Shattering of Ro')], max_length=20, null=True),
        ),
        migrations.RunPython(label_beta, label_classic),
    ]
