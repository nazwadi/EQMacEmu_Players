# Every registered source artifact is public: there is no publish step, so the flag that hid one goes.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('patch', '0093_forum_thread_captures'),
    ]

    operations = [
        migrations.RemoveField(model_name='sourceartifact', name='published'),
    ]
