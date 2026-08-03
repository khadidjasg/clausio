from django.conf import settings
from django.db import models

from .plans import DEFAULT_PLAN_ID, PLAN_IDS


class Subscription(models.Model):
    """Abonnement FACTICE d'un utilisateur : aucun paiement reel n'est
    traite. Persiste juste le choix de plan pour que le frontend reste
    coherent apres rechargement/reconnexion."""

    class BillingCycle(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        YEARLY = "yearly", "Yearly"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription"
    )
    plan_id = models.CharField(
        max_length=20,
        choices=[(pid, pid) for pid in PLAN_IDS],
        default=DEFAULT_PLAN_ID,
    )
    billing_cycle = models.CharField(
        max_length=10, choices=BillingCycle.choices, default=BillingCycle.MONTHLY
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.user} -> {self.plan_id} ({self.billing_cycle})"
