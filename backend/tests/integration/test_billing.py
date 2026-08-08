from datetime import timedelta

import pytest
from django.utils import timezone

from apps.billing.models import Subscription


@pytest.mark.django_db
class TestPlansList:
    def test_plans_are_public_no_auth_needed(self, api_client):
        response = api_client.get("/api/billing/plans/")
        assert response.status_code == 200
        assert len(response.data) == 3
        plan_ids = [p["id"] for p in response.data]
        assert plan_ids == ["starter", "pro", "business"]

    def test_pro_plan_is_marked_popular(self, api_client):
        response = api_client.get("/api/billing/plans/")
        pro = next(p for p in response.data if p["id"] == "pro")
        assert pro["popular"] is True


@pytest.mark.django_db
class TestCurrentSubscription:
    def test_requires_authentication(self, api_client):
        response = api_client.get("/api/billing/subscription/")
        assert response.status_code == 401

    def test_new_user_gets_free_starter_plan_by_default(self, authenticated_client, user):
        response = authenticated_client.get("/api/billing/subscription/")
        assert response.status_code == 200
        assert response.data["planId"] == "starter"
        assert response.data["billingCycle"] == "monthly"
        assert Subscription.objects.filter(user=user).exists()

    def test_overdue_active_subscription_flips_to_expired_on_read(self, authenticated_client, user):
        Subscription.objects.create(
            user=user,
            plan_id="pro",
            billing_cycle="monthly",
            status=Subscription.Status.ACTIVE,
            end_date=timezone.now() - timedelta(days=1),
        )
        response = authenticated_client.get("/api/billing/subscription/")
        assert response.status_code == 200
        assert response.data["status"] == "expired"
        assert Subscription.objects.get(user=user).status == Subscription.Status.EXPIRED

    def test_subscription_with_future_end_date_stays_active(self, authenticated_client, user):
        Subscription.objects.create(
            user=user,
            plan_id="pro",
            billing_cycle="monthly",
            status=Subscription.Status.ACTIVE,
            end_date=timezone.now() + timedelta(days=10),
        )
        response = authenticated_client.get("/api/billing/subscription/")
        assert response.data["status"] == "active"


@pytest.mark.django_db
class TestSubscribe:
    def test_requires_authentication(self, api_client):
        response = api_client.post(
            "/api/billing/subscribe/", {"planId": "pro", "billingCycle": "monthly"}
        )
        assert response.status_code == 401

    def test_upgrade_to_pro_persists(self, authenticated_client, user):
        response = authenticated_client.post(
            "/api/billing/subscribe/", {"planId": "pro", "billingCycle": "yearly"}
        )
        assert response.status_code == 200
        assert response.data["planId"] == "pro"
        assert response.data["billingCycle"] == "yearly"

        subscription = Subscription.objects.get(user=user)
        assert subscription.plan_id == "pro"
        assert subscription.billing_cycle == "yearly"

    def test_rejects_unknown_plan(self, authenticated_client):
        response = authenticated_client.post(
            "/api/billing/subscribe/",
            {"planId": "plan_that_does_not_exist", "billingCycle": "monthly"},
        )
        assert response.status_code == 400
        assert "planId" in response.data

    def test_rejects_invalid_billing_cycle(self, authenticated_client):
        response = authenticated_client.post(
            "/api/billing/subscribe/", {"planId": "pro", "billingCycle": "weekly"}
        )
        assert response.status_code == 400
        assert "billingCycle" in response.data

    def test_no_payment_fields_required(self, authenticated_client):
        """Fake version: no card, no payment field is ever required -
        just planId and billingCycle."""
        response = authenticated_client.post(
            "/api/billing/subscribe/", {"planId": "business", "billingCycle": "monthly"}
        )
        assert response.status_code == 200

    def test_downgrade_back_to_starter_works(self, authenticated_client, user):
        authenticated_client.post(
            "/api/billing/subscribe/", {"planId": "pro", "billingCycle": "monthly"}
        )
        response = authenticated_client.post(
            "/api/billing/subscribe/", {"planId": "starter", "billingCycle": "monthly"}
        )
        assert response.status_code == 200
        assert response.data["planId"] == "starter"
