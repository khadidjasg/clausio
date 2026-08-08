from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response

from apps.activity.services import log_activity

from .models import BillingRecord, Subscription
from .plans import PLANS, get_plan


class SubscriptionSerializer(serializers.ModelSerializer):
    planId = serializers.CharField(source="plan_id")
    billingCycle = serializers.CharField(source="billing_cycle")
    status = serializers.CharField(read_only=True)
    autoRenew = serializers.BooleanField(source="auto_renew")
    startDate = serializers.DateTimeField(source="start_date", read_only=True)
    endDate = serializers.DateTimeField(source="end_date", read_only=True)

    class Meta:
        model = Subscription
        fields = [
            "planId",
            "billingCycle",
            "status",
            "autoRenew",
            "startDate",
            "endDate",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class BillingRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillingRecord
        fields = ["id", "date", "amount", "currency", "status", "plan", "description"]
        read_only_fields = fields


@extend_schema(
    tags=["Billing"],
    summary="List available plans",
    description=(
        "Public pricing-page data: every plan's limits, price and feature "
        "flags. No authentication required."
    ),
    responses={200: {"type": "array", "items": {"type": "object"}}},
)
class PlansListView(generics.GenericAPIView):
    """Public list of plans (pricing page)."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(PLANS)


def _apply_expiry(subscription: Subscription) -> Subscription:
    """Lazily flips an overdue active subscription to EXPIRED.
    Checked on every read since there is no background task scheduler."""
    if (
        subscription.status == Subscription.Status.ACTIVE
        and subscription.end_date is not None
        and subscription.end_date < timezone.now()
    ):
        subscription.status = Subscription.Status.EXPIRED
        subscription.save(update_fields=["status", "updated_at"])
    return subscription


@extend_schema(
    tags=["Billing"],
    summary="Get the current subscription",
    description=(
        "Returns the authenticated user's subscription, auto-created on Starter "
        "plan on first call. Lazily flips to EXPIRED if the end date has passed."
    ),
)
class CurrentSubscriptionView(generics.GenericAPIView):
    """Returns the user's subscription (auto-created on first call)."""

    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        subscription = _apply_expiry(subscription)
        return Response(SubscriptionSerializer(subscription).data)


@extend_schema(
    tags=["Billing"],
    summary="Subscribe to a plan",
    description=(
        "Changes the user's plan (stub — no real payment processing is performed). "
        "Creates a billing record for paid plans."
    ),
    request=inline_serializer(
        "SubscribeRequest",
        {
            "planId": serializers.CharField(
                help_text="One of the plan ids returned by GET /billing/plans/."
            ),
            "billingCycle": serializers.ChoiceField(
                choices=["monthly", "yearly"], default="monthly"
            ),
        },
    ),
    responses={
        200: SubscriptionSerializer,
        400: OpenApiResponse(description="Unknown planId or invalid billingCycle."),
    },
)
class SubscribeView(generics.GenericAPIView):
    """Changes the user's plan. Stub: no real payment processing."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        plan_id = request.data.get("planId")
        billing_cycle = request.data.get("billingCycle", "monthly")

        plan = get_plan(plan_id)
        if plan is None:
            return Response({"planId": "Unknown plan."}, status=status.HTTP_400_BAD_REQUEST)
        if billing_cycle not in ("monthly", "yearly"):
            return Response(
                {"billingCycle": "Must be 'monthly' or 'yearly'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        previous_plan_id = subscription.plan_id
        now = timezone.now()

        subscription.plan_id = plan_id
        subscription.billing_cycle = billing_cycle
        subscription.status = Subscription.Status.ACTIVE
        subscription.auto_renew = True
        subscription.start_date = now
        subscription.end_date = now + subscription.period_length()
        subscription.save()

        if plan["price"] > 0:
            BillingRecord.objects.create(
                user=request.user,
                amount=plan["price"],
                currency=plan["currency"],
                status=BillingRecord.Status.PAID,
                plan=plan["name"],
                description=f"{plan['name']} Plan - {billing_cycle.capitalize()} subscription",
            )

        log_activity(
            owner=request.user,
            title="Plan changed" if previous_plan_id != plan_id else "Plan renewed",
            description=f"Now on {plan['name']} ({billing_cycle})",
            source="Manual",
        )

        return Response(SubscriptionSerializer(subscription).data)


@extend_schema(
    tags=["Billing"],
    summary="Cancel the current subscription",
    description=(
        "Marks the subscription as cancelled and turns off auto-renewal. "
        "Access is not revoked immediately — it lapses at `endDate`."
    ),
)
class CancelSubscriptionView(generics.GenericAPIView):
    """Marks the subscription as cancelled and stops auto-renewal."""

    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        subscription.status = Subscription.Status.CANCELLED
        subscription.auto_renew = False
        subscription.save(update_fields=["status", "auto_renew", "updated_at"])

        log_activity(
            owner=request.user,
            title="Subscription cancelled",
            description=f"{subscription.plan_id.capitalize()} plan - auto-renew turned off",
            source="Manual",
        )

        return Response(SubscriptionSerializer(subscription).data)


@extend_schema(
    tags=["Billing"],
    summary="Renew the current subscription",
    description=(
        "Reactivates the subscription for a fresh billing period on the current "
        "plan and creates a billing record for paid plans."
    ),
)
class RenewSubscriptionView(generics.GenericAPIView):
    """Reactivates the subscription for a fresh billing period."""

    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        plan = get_plan(subscription.plan_id)
        now = timezone.now()

        subscription.status = Subscription.Status.ACTIVE
        subscription.auto_renew = True
        subscription.start_date = now
        subscription.end_date = now + subscription.period_length()
        subscription.save()

        if plan and plan["price"] > 0:
            BillingRecord.objects.create(
                user=request.user,
                amount=plan["price"],
                currency=plan["currency"],
                status=BillingRecord.Status.PAID,
                plan=plan["name"],
                description=f"{plan['name']} Plan - renewal ({subscription.billing_cycle})",
            )

        log_activity(
            owner=request.user,
            title="Subscription renewed",
            description=(
                f"{plan['name'] if plan else subscription.plan_id} - "
                f"{subscription.billing_cycle}"
            ),
            source="Manual",
        )

        return Response(SubscriptionSerializer(subscription).data)


@extend_schema(
    tags=["Billing"],
    summary="List billing history",
    description=(
        "Returns the authenticated user's past billing records (invoices), "
        "most recent first."
    ),
)
class BillingHistoryView(generics.ListAPIView):
    """Returns the user's billing records."""

    serializer_class = BillingRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BillingRecord.objects.none()
        return BillingRecord.objects.filter(user=self.request.user)
