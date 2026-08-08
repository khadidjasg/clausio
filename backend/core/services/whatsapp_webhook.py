"""Handles incoming WhatsApp Business API webhook events (Meta Cloud API).

Every error is caught and recorded on WhatsAppEvent.error_reason.
Unhandled exceptions would get the webhook disabled by Meta.
"""

import requests
from django.conf import settings

from core.services.pipeline import launch_processing_pipeline

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"

# Recognized but not yet handled by the AI pipeline.
_SUPPORTED_MEDIA_TYPES = {"audio", "video"}


def handle_incoming_whatsapp_event(payload: dict):
    from apps.activity.services import log_activity
    from apps.integrations.models import WhatsAppEvent

    event = WhatsAppEvent.objects.create(payload=payload)

    try:
        message = _extract_message(payload)
        if message is None:
            event.error_reason = "Payload has no usable message (status event, etc.)"
            event.save(update_fields=["error_reason"])
            return event

        phone_number = message.get("from")
        project, client = _resolve_project(phone_number)
        event.matched_client = client
        if project is None:
            event.error_reason = (
                f"No client/project found for number {phone_number!r}"
                if client is None
                else "Client found but no associated project"
            )
            event.save(update_fields=["matched_client", "error_reason"])
            return event

        if not _plan_includes_live_webhook(project.owner):
            # Enforced plan gating: Starter does not include live webhook.
            event.error_reason = (
                "Live WhatsApp webhook is not included in this workspace's "
                "plan (Starter) -- upgrade to Pro or Business to enable it."
            )
            event.save(update_fields=["matched_client", "error_reason"])
            return event

        deposit = _create_deposit_from_message(message, project)
        if deposit is None:
            message_type = message.get("type")
            if message_type in _SUPPORTED_MEDIA_TYPES:
                event.error_reason = (
                    f"Media download failed ({message_type}): "
                    "check WHATSAPP_ACCESS_TOKEN (token expired or missing?)"
                )
            else:
                event.error_reason = f"Unsupported message type: {message_type}"
            event.save(update_fields=["matched_client", "error_reason"])
            return event

        event.deposit = deposit
        event.processed = True
        event.save(update_fields=["matched_client", "deposit", "processed"])

        # Logged immediately on receipt so the feed shows activity before
        # AI processing completes.
        log_activity(
            owner=project.owner,
            title="WhatsApp message received",
            description=f"{project.name} · {client.name} · {message.get('type', 'text')}",
            source="Upload",
            project=project,
            client=client,
        )

        launch_processing_pipeline(deposit.id)

    except Exception as exc:  # noqa: BLE001 - deliberate catch-all, see module docstring
        event.error_reason = f"Unexpected error: {exc}"[:255]
        event.save(update_fields=["error_reason"])

    return event


def _extract_message(payload: dict) -> dict | None:
    """Extracts the first usable message from a Meta payload."""
    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        return entry["messages"][0]
    except (KeyError, IndexError, TypeError):
        return None


def _resolve_project(phone_number: str | None):
    """Matches an incoming message to a client/project by phone number
    (E.164 format). Returns (project, client); project may be None."""
    from apps.clients.models import Client

    if not phone_number:
        return None, None

    normalized = phone_number if phone_number.startswith("+") else f"+{phone_number}"
    client = Client.objects.filter(phone_number=normalized).first()
    if client is None:
        return None, None

    project = client.projects.order_by("-created_at").first()
    return project, client


def _plan_includes_live_webhook(owner) -> bool:
    """Checks whether the owner's plan includes the live webhook feature."""
    from apps.billing.models import Subscription
    from apps.billing.plans import get_plan

    subscription, _ = Subscription.objects.get_or_create(user=owner)
    plan = get_plan(subscription.plan_id)
    if plan is None:
        return False

    return any(
        f["label"] == "Live WhatsApp webhook" and f["included"] for f in plan["features"]
    )


def _create_deposit_from_message(message: dict, project):
    from apps.deposits.models import Deposit

    message_type = message.get("type", "text")

    if message_type == "text":
        return Deposit.objects.create(
            project=project,
            source_type=Deposit.SourceType.WHATSAPP_LIVE,
            raw_text=message.get("text", {}).get("body", ""),
        )

    if message_type in _SUPPORTED_MEDIA_TYPES:
        media_info = message.get(message_type, {})
        media_id = media_info.get("id")
        if not media_id:
            return None

        file_bytes, filename, _mime_type = download_whatsapp_media(media_id)
        if file_bytes is None:
            return None

        from django.core.files.base import ContentFile

        source_type = (
            Deposit.SourceType.AUDIO if message_type == "audio" else Deposit.SourceType.VIDEO
        )
        deposit = Deposit.objects.create(project=project, source_type=source_type)
        deposit.file.save(filename, ContentFile(file_bytes), save=True)
        return deposit

    # image, document, contacts, stickers — recognized but not yet handled.
    return None


def download_whatsapp_media(media_id: str):
    """Downloads a WhatsApp media file in two steps (Meta API requirement):
    1) fetch temporary URL from media_id
    2) download binary content from that URL
    Returns (bytes, filename, mime_type) or (None, None, None)."""
    headers = {"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}"}

    try:
        meta_response = requests.get(f"{GRAPH_API_BASE}/{media_id}", headers=headers, timeout=10)
        meta_response.raise_for_status()
        media_meta = meta_response.json()
        media_url = media_meta["url"]
        mime_type = media_meta.get("mime_type", "application/octet-stream")

        content_response = requests.get(media_url, headers=headers, timeout=30)
        content_response.raise_for_status()
    except (requests.RequestException, KeyError):
        return None, None, None

    extension = mime_type.split("/")[-1].split(";")[0]
    filename = f"{media_id}.{extension}"
    return content_response.content, filename, mime_type


def verify_webhook_signature(payload_body: bytes, signature_header: str | None) -> bool:
    """Verifies the HMAC-SHA256 signature from Meta's X-Hub-Signature-256 header."""
    import hashlib
    import hmac

    if not settings.WHATSAPP_APP_SECRET:
        # Allowed only in development. Production must always verify.
        return bool(settings.DEBUG)

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        settings.WHATSAPP_APP_SECRET.encode(), payload_body, hashlib.sha256
    ).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)
