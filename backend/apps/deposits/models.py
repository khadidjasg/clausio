from django.db import models

from apps.clients.models import Project


class Deposit(models.Model):
    """
    A deposit = a raw source to be processed to generate the spec document.
    Can come from a manual upload (audio/video/WhatsApp export) or from the
    live WhatsApp webhook.
    """

    class SourceType(models.TextChoices):
        AUDIO = "audio", "Audio"
        VIDEO = "video", "Video"
        WHATSAPP_EXPORT = "whatsapp_export", "WhatsApp export (fallback)"
        WHATSAPP_LIVE = "whatsapp_live", "WhatsApp live (webhook)"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        TRANSCRIBING = "transcribing", "Transcribing"
        TRANSCRIBED = "transcribed", "Transcribed"
        FAILED = "failed", "Failed"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="deposits")
    source_type = models.CharField(max_length=20, choices=SourceType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    file = models.FileField(upload_to="deposits/%Y/%m/", blank=True, null=True)
    raw_text = models.TextField(blank=True, help_text="Raw text for WhatsApp-type deposits")
    transcript = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Deposit {self.get_source_type_display()} - project {self.project_id}"
