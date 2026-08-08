from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from .plans import DEFAULT_PLAN_ID, PLAN_IDS


class Subscription(models.Model):
    """Stub subscription model. No real payment processing — persists
    plan state so the frontend stays consistent across reloads."""

    class BillingCycle(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        YEARLY = "yearly", "Yearly"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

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
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    auto_renew = models.BooleanField(default=True)
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def period_length(self) -> timedelta:
        return timedelta(days=30 if self.billing_cycle == self.BillingCycle.MONTHLY else 365)

    def __str__(self) -> str:
        return f"{self.user} -> {self.plan_id} ({self.billing_cycle})"


class BillingRecord(models.Model):
    """A line item in the user's billing history."""

    class Status(models.TextChoices):
        PAID = "paid", "Paid"
        PENDING = "pending", "Pending"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="billing_records"
    )
    date = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=5, default="$")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PAID)
    plan = models.CharField(max_length=50)
    description = models.CharField(max_length=255)

    class Meta:
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.user} · {self.plan} · {self.amount}{self.currency}"
