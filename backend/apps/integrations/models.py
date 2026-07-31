from django.db import models


class WhatsAppEvent(models.Model):
    """Log brut de chaque evenement recu du webhook Meta (utile pour debug/audit)."""

    payload = models.JSONField()
    processed = models.BooleanField(default=False)
    matched_client = models.ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="whatsapp_events",
    )
    deposit = models.ForeignKey(
        "deposits.Deposit",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="whatsapp_events",
    )
    error_reason = models.CharField(
        max_length=255, blank=True, help_text="Rempli si l'evenement n'a pas pu etre traite"
    )
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
