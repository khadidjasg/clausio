from django.db import models

from apps.clients.models import Project


class Deposit(models.Model):
    """
    Un depot = une source brute a traiter pour generer le cahier des charges.
    Peut venir d'un upload manuel (audio/video/export WhatsApp) ou du webhook WhatsApp live.
    """

    class SourceType(models.TextChoices):
        AUDIO = "audio", "Audio"
        VIDEO = "video", "Video"
        WHATSAPP_EXPORT = "whatsapp_export", "Export WhatsApp (fallback)"
        WHATSAPP_LIVE = "whatsapp_live", "WhatsApp en direct (webhook)"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        TRANSCRIBING = "transcribing", "Transcription en cours"
        TRANSCRIBED = "transcribed", "Transcrit"
        FAILED = "failed", "Echec"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="deposits")
    source_type = models.CharField(max_length=20, choices=SourceType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    file = models.FileField(upload_to="deposits/%Y/%m/", blank=True, null=True)
    raw_text = models.TextField(blank=True, help_text="Texte brut si depot type WhatsApp")
    transcript = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Depot {self.get_source_type_display()} - projet {self.project_id}"
