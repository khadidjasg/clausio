from django.apps import AppConfig


class DepositsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.deposits"

    def ready(self):
        # Registers the post_delete cleanup signal (see signals.py) so it's
        # connected once the app registry is fully loaded.
        from . import signals  # noqa: F401
