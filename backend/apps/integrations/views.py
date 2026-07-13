from django.conf import settings
from django.http import HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.services.whatsapp_webhook import handle_incoming_whatsapp_event


class WhatsAppWebhookView(APIView):
    """
    Point d'entree du webhook WhatsApp Business (Meta Cloud API).
    GET : verification d'abonnement exigee par Meta.
    POST : reception des messages (texte, audio, image, video).
    """

    permission_classes = [AllowAny]

    def get(self, request):
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        if mode == "subscribe" and token == settings.WHATSAPP_VERIFY_TOKEN:
            return HttpResponse(challenge)
        return Response(status=403)

    def post(self, request):
        handle_incoming_whatsapp_event(request.data)
        return Response(status=200)
