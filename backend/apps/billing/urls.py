from django.urls import path

from .views import (
    BillingHistoryView,
    CancelSubscriptionView,
    CurrentSubscriptionView,
    PlansListView,
    RenewSubscriptionView,
    SubscribeView,
)

urlpatterns = [
    path("plans/", PlansListView.as_view(), name="billing_plans"),
    path("subscription/", CurrentSubscriptionView.as_view(), name="billing_subscription"),
    path("subscribe/", SubscribeView.as_view(), name="billing_subscribe"),
    path(
        "subscription/cancel/",
        CancelSubscriptionView.as_view(),
        name="billing_subscription_cancel",
    ),
    path(
        "subscription/renew/",
        RenewSubscriptionView.as_view(),
        name="billing_subscription_renew",
    ),
    path("history/", BillingHistoryView.as_view(), name="billing_history"),
]
