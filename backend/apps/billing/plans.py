"""
Definition des plans d'abonnement Clausio.

Version FACTICE assumee : aucun vrai paiement n'est traite ici. Les boutons
"Upgrade" fonctionnent (changent le plan de l'utilisateur en base, de facon
persistante), mais aucune carte bancaire n'est jamais demandee ni debitee.

Integrer un vrai fournisseur de paiement (Stripe et consorts) plus tard ne
demanderait de toucher que la vue SubscribeView ci-dessous : le contrat API
(GET /plans/, GET /subscription/, POST /subscribe/) resterait identique pour
le frontend, donc migrer vers un vrai paiement plus tard = zero changement
cote React.
"""

PLANS = [
    {
        "id": "starter",
        "name": "Starter",
        "description": "Pour decouvrir Clausio et tester sur quelques projets.",
        "icon": "sparkle",
        "price": 0,
        "currency": "$",
        "popular": False,
        "limits": {
            "projects": 3,
            "teamMembers": 1,
            "aiGenerations": 10,
            "storage": "500 Mo",
        },
        "features": [
            {"label": "Depot audio/video", "included": True},
            {"label": "Import export WhatsApp", "included": True},
            {"label": "Generation IA du cahier des charges", "included": True},
            {"label": "Webhook WhatsApp en direct", "included": False},
            {"label": "Support prioritaire", "included": False},
        ],
    },
    {
        "id": "pro",
        "name": "Pro",
        "description": "Pour les freelances actifs avec plusieurs clients en parallele.",
        "icon": "crown",
        "price": 19,
        "currency": "$",
        "popular": True,
        "limits": {
            "projects": "unlimited",
            "teamMembers": 3,
            "aiGenerations": 200,
            "storage": "20 Go",
        },
        "features": [
            {"label": "Depot audio/video", "included": True},
            {"label": "Import export WhatsApp", "included": True},
            {"label": "Generation IA du cahier des charges", "included": True},
            {"label": "Webhook WhatsApp en direct", "included": True},
            {"label": "Support prioritaire", "included": False},
        ],
    },
    {
        "id": "business",
        "name": "Business",
        "description": "Pour les agences avec plusieurs freelances et clients simultanes.",
        "icon": "building",
        "price": 49,
        "currency": "$",
        "popular": False,
        "limits": {
            "projects": "unlimited",
            "teamMembers": "unlimited",
            "aiGenerations": "unlimited",
            "storage": "100 Go",
        },
        "features": [
            {"label": "Depot audio/video", "included": True},
            {"label": "Import export WhatsApp", "included": True},
            {"label": "Generation IA du cahier des charges", "included": True},
            {"label": "Webhook WhatsApp en direct", "included": True},
            {
                "label": "Support prioritaire",
                "included": True,
                "tooltip": "Reponse sous 4h ouvrees",
            },
        ],
    },
]

PLAN_IDS = [plan["id"] for plan in PLANS]
DEFAULT_PLAN_ID = "starter"


def get_plan(plan_id: str) -> dict | None:
    return next((p for p in PLANS if p["id"] == plan_id), None)
