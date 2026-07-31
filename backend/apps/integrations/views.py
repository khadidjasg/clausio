from django.conf import settings
from django.http import HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core.services.whatsapp_webhook import handle_incoming_whatsapp_event, verify_webhook_signature


class WhatsAppWebhookThrottle(AnonRateThrottle):
    """Meta peut envoyer beaucoup de messages rapidement (rafale) : limite
    genereuse par rapport a l'auth, mais bornee quand meme (voir jour 10)."""

    scope = "whatsapp_webhook"


class WhatsAppWebhookView(APIView):
    """
    Point d'entree du webhook WhatsApp Business (Meta Cloud API).
    GET : verification d'abonnement exigee par Meta.
    POST : reception des messages (texte, audio, image, video).
    """

    permission_classes = [AllowAny]
    throttle_classes = [WhatsAppWebhookThrottle]

    def get(self, request):
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        if mode == "subscribe" and token == settings.WHATSAPP_VERIFY_TOKEN:
            return HttpResponse(challenge)
        return Response(status=403)

    def post(self, request):
        signature = request.headers.get("X-Hub-Signature-256")
        if not verify_webhook_signature(request.body, signature):
            return Response({"detail": "Signature invalide."}, status=403)

        handle_incoming_whatsapp_event(request.data)
        # Toujours 200 cote Meta, meme si le message n'a pas pu etre rattache
        # (voir error_reason sur WhatsAppEvent) : un code d'erreur ferait
        # que Meta reessaie en boucle et peut finir par desactiver le webhook.
        return Response(status=200)
