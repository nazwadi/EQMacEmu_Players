from django.apps import AppConfig


class PatchConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'patch'

    def ready(self):
        from . import checks  # noqa: F401  (registers the archive's database checks)
