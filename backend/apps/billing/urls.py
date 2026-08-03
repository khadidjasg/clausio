from django.urls import path

from .views import CurrentSubscriptionView, PlansListView, SubscribeView

urlpatterns = [
    path("plans/", PlansListView.as_view(), name="billing_plans"),
    path("subscription/", CurrentSubscriptionView.as_view(), name="billing_subscription"),
    path("subscribe/", SubscribeView.as_view(), name="billing_subscribe"),
]
