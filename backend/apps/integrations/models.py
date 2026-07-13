from django.db import models


class WhatsAppEvent(models.Model):
    """Log brut de chaque evenement recu du webhook Meta, avant traitement (utile pour debug/audit)."""

    payload = models.JSONField()
    processed = models.BooleanField(default=False)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
