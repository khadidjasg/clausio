from django.conf import settings
from django.db import models


class ActiveDraft(models.Model):
    """The user's scratch document in the editor. One per user.
    Not tied to a specific project — real specifications are in apps.specs."""

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="active_draft"
    )
    # Optional project link (set from the editor). Still one draft per user.
    project = models.ForeignKey(
        "clients.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_drafts",
    )
    contract_id = models.CharField(max_length=64, blank=True, default="")
    title = models.CharField(max_length=255, blank=True, default="Untitled document")
    client_name = models.CharField(max_length=255, blank=True, default="")
    project_name = models.CharField(max_length=255, blank=True, default="")
    language = models.CharField(max_length=32, blank=True, default="English")
    source = models.CharField(
        max_length=16,
        choices=[("ai-generated", "AI generated"), ("manual", "Manual")],
        default="manual",
    )
    # List[dict] of sections. Content may contain sanitized HTML.
    sections = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Active draft of {self.owner} - {self.title}"


class DraftImage(models.Model):
    """Inline image uploaded from the editor. Referenced by URL in section HTML."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="draft_images"
    )
    image = models.FileField(upload_to="editor_images/%Y/%m/")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Draft image #{self.pk} ({self.owner})"
