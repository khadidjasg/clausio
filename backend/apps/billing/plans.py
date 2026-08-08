"""
Stub subscription plans. No real payment processing.
The API contract (GET /plans/, GET /subscription/, POST /subscribe/)
is designed to stay stable when a real provider (Stripe, etc.)
is integrated later.
"""

PLANS = [
    {
        "id": "starter",
        "name": "Starter",
        "description": "To discover Clausio and try it out on a few projects.",
        "icon": "sparkle",
        "price": 0,
        "currency": "$",
        "popular": False,
        "limits": {
            "projects": 3,
            "teamMembers": 1,
            "aiGenerations": 10,
            "storage": "500 MB",
        },
        "features": [
            {"label": "Audio/video deposit", "included": True},
            {"label": "WhatsApp export import", "included": True},
            {"label": "AI spec document generation", "included": True},
            {"label": "Live WhatsApp webhook", "included": False},
            {"label": "Priority support", "included": False},
        ],
    },
    {
        "id": "pro",
        "name": "Pro",
        "description": "For active freelancers juggling several clients at once.",
        "icon": "crown",
        "price": 19,
        "currency": "$",
        "popular": True,
        "limits": {
            "projects": "unlimited",
            "teamMembers": 3,
            "aiGenerations": 200,
            "storage": "20 GB",
        },
        "features": [
            {"label": "Audio/video deposit", "included": True},
            {"label": "WhatsApp export import", "included": True},
            {"label": "AI spec document generation", "included": True},
            {"label": "Live WhatsApp webhook", "included": True},
            {"label": "Priority support", "included": False},
        ],
    },
    {
        "id": "business",
        "name": "Business",
        "description": "For agencies with several freelancers and clients at once.",
        "icon": "building",
        "price": 49,
        "currency": "$",
        "popular": False,
        "limits": {
            "projects": "unlimited",
            "teamMembers": "unlimited",
            "aiGenerations": "unlimited",
            "storage": "100 GB",
        },
        "features": [
            {"label": "Audio/video deposit", "included": True},
            {"label": "WhatsApp export import", "included": True},
            {"label": "AI spec document generation", "included": True},
            {"label": "Live WhatsApp webhook", "included": True},
            {
                "label": "Priority support",
                "included": True,
                "tooltip": "Response within 4 business hours",
            },
        ],
    },
]

PLAN_IDS = [plan["id"] for plan in PLANS]
DEFAULT_PLAN_ID = "starter"


def get_plan(plan_id: str) -> dict | None:
    return next((p for p in PLANS if p["id"] == plan_id), None)
