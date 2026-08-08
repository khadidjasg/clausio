from django.conf import settings
from django.db import models


class UserPreferences(models.Model):
    """Per-user preferences (Settings page, 'Preferences' tab).
    One row per user, created on first access."""

    class ExportFormat(models.TextChoices):
        PDF = "PDF", "PDF"
        DOCX = "DOCX", "DOCX"
        MARKDOWN = "Markdown", "Markdown"

    class AIOutputLanguage(models.TextChoices):
        ENGLISH = "English", "English"
        FRENCH = "Français", "Français"
        ARABIC = "Arabic", "Arabic"

    class Theme(models.TextChoices):
        LIGHT = "light", "Light"
        DARK = "dark", "Dark"
        SYSTEM = "system", "System"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferences"
    )
    auto_generate_spec = models.BooleanField(default=True)
    auto_save = models.BooleanField(default=True)
    default_export_format = models.CharField(
        max_length=10, choices=ExportFormat.choices, default=ExportFormat.PDF
    )
    ai_output_language = models.CharField(
        max_length=10, choices=AIOutputLanguage.choices, default=AIOutputLanguage.ENGLISH
    )
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT)
    notifications = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Preferences for {self.user}"


class WorkspaceSettings(models.Model):
    """Per-user workspace configuration (branding, security, integrations).
    Clausio is single-tenant per freelancer today, so this is a OneToOne on
    the user rather than a separate 'organisation' model."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workspace_settings"
    )
    auto_generate_spec = models.BooleanField(default=True)
    auto_save = models.BooleanField(default=True)
    default_export_format = models.CharField(
        max_length=10,
        choices=UserPreferences.ExportFormat.choices,
        default=UserPreferences.ExportFormat.PDF,
    )
    ai_output_language = models.CharField(
        max_length=10,
        choices=UserPreferences.AIOutputLanguage.choices,
        default=UserPreferences.AIOutputLanguage.ENGLISH,
    )
    default_template = models.CharField(max_length=100, blank=True, default="Standard")

    # Kept as JSON: nested, optional, and mirrors the frontend's
    # WorkspaceSettings['branding' | 'security' | 'integrations'] shape
    # exactly, so no per-field migration is needed as those groups evolve.
    branding = models.JSONField(default=dict, blank=True)
    security = models.JSONField(default=dict, blank=True)
    integrations = models.JSONField(default=dict, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Workspace settings for {self.user}"


class SystemSettings(models.Model):
    """Single, app-wide row describing platform status/feature flags.
    Read-only from the API; edited by staff via /admin/."""

    maintenance_mode = models.BooleanField(default=False)
    version = models.CharField(max_length=20, default="1.0.0")

    feature_ai_generation = models.BooleanField(default=True)
    feature_document_editor = models.BooleanField(default=True)
    feature_team_collaboration = models.BooleanField(default=True)
    feature_analytics = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "system settings"

    def __str__(self) -> str:
        return f"System settings (v{self.version})"

    @classmethod
    def current(cls) -> "SystemSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
