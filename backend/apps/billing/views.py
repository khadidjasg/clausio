from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response

from .models import Subscription
from .plans import PLANS, get_plan


class SubscriptionSerializer(serializers.ModelSerializer):
    planId = serializers.CharField(source="plan_id")
    billingCycle = serializers.CharField(source="billing_cycle")

    class Meta:
        model = Subscription
        fields = ["planId", "billingCycle", "updated_at"]
        read_only_fields = ["updated_at"]


class PlansListView(generics.GenericAPIView):
    """GET /api/billing/plans/ -> liste publique des plans (page de pricing,
    consultable meme sans etre connecte)."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(PLANS)


class CurrentSubscriptionView(generics.GenericAPIView):
    """GET /api/billing/subscription/ -> l'abonnement de l'utilisateur
    connecte (cree automatiquement sur le plan gratuit au premier appel)."""

    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        return Response(SubscriptionSerializer(subscription).data)


class SubscribeView(generics.GenericAPIView):
    """POST {planId, billingCycle} -> change le plan de l'utilisateur.
    FACTICE : aucun paiement n'est demande ni traite, voir plans.py."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        plan_id = request.data.get("planId")
        billing_cycle = request.data.get("billingCycle", "monthly")

        if get_plan(plan_id) is None:
            return Response({"planId": "Plan inconnu."}, status=status.HTTP_400_BAD_REQUEST)
        if billing_cycle not in ("monthly", "yearly"):
            return Response(
                {"billingCycle": "Doit etre 'monthly' ou 'yearly'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        subscription.plan_id = plan_id
        subscription.billing_cycle = billing_cycle
        subscription.save(update_fields=["plan_id", "billing_cycle", "updated_at"])

        return Response(SubscriptionSerializer(subscription).data)
