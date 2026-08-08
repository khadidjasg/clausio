from django.db import models


class WhatsAppEvent(models.Model):
    """Raw log of every event received from the Meta webhook (useful for debugging/auditing)."""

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
        max_length=255, blank=True, help_text="Filled in if the event could not be processed"
    )
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
