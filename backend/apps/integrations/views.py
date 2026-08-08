from django.conf import settings
from django.http import HttpResponse
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core.services.whatsapp_webhook import handle_incoming_whatsapp_event, verify_webhook_signature


class WhatsAppWebhookThrottle(AnonRateThrottle):
    """Meta sends messages in bursts: generous but bounded rate limit."""

    scope = "whatsapp_webhook"


@extend_schema_view(
    get=extend_schema(
        summary="Verify the WhatsApp webhook subscription",
        description=(
            "Called once by Meta when configuring the webhook in the Meta "
            "developer dashboard. Not intended to be called manually."
        ),
        parameters=[
            OpenApiParameter(
                "hub.mode", str, OpenApiParameter.QUERY, description="Always `subscribe`."
            ),
            OpenApiParameter(
                "hub.verify_token",
                str,
                OpenApiParameter.QUERY,
                description="Must match `WHATSAPP_VERIFY_TOKEN`.",
            ),
            OpenApiParameter(
                "hub.challenge",
                str,
                OpenApiParameter.QUERY,
                description="Value echoed back on success.",
            ),
        ],
        responses={
            200: OpenApiResponse(description="Challenge echoed back — subscription confirmed."),
            403: OpenApiResponse(description="Invalid mode or verify token."),
        },
    ),
    post=extend_schema(
        summary="Receive a WhatsApp Business event",
        description=(
            "Entry point for incoming WhatsApp messages (text, audio, image, "
            "video), pushed by Meta's Cloud API. Requests are authenticated via "
            "the `X-Hub-Signature-256` HMAC header, not a bearer token. Always "
            "answers 200 — even on internal processing failures — to avoid "
            "triggering Meta's retry/disablement logic."
        ),
        request={
            "application/json": {
                "type": "object",
                "description": "Meta WhatsApp Cloud API event payload.",
            }
        },
        responses={
            200: OpenApiResponse(description="Event accepted for processing."),
            403: OpenApiResponse(description="Missing or invalid `X-Hub-Signature-256` signature."),
        },
    ),
)
@extend_schema(tags=["Integrations"])
class WhatsAppWebhookView(APIView):
    """
    Entry point for the WhatsApp Business webhook (Meta Cloud API).
    GET: subscription verification required by Meta.
    POST: receives incoming messages (text, audio, image, video).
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
            return Response({"detail": "Invalid signature."}, status=403)

        handle_incoming_whatsapp_event(request.data)
        # Always 200 to Meta, even on processing failures. A non-200 would
        # trigger retry loops and eventual webhook disablement.
        return Response(status=200)
