"""Traitement des evenements entrants du webhook WhatsApp Business API (Meta Cloud API).

Ne plante jamais silencieusement (jour 10) : toute erreur est capturee et
tracee sur le WhatsAppEvent via error_reason, jamais une exception non geree
qui ferait planter le webhook (Meta desactive un webhook qui echoue trop).
"""

import requests
from django.conf import settings

from core.services.pipeline import launch_processing_pipeline

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"

# Types de message geres par le pipeline IA existant. Les images/documents/
# contacts sont reconnus mais pas traites (aucun client IA image aujourd'hui,
# voir core/infrastructure/ai_client.py) : transparence, pas de perte silencieuse.
_SUPPORTED_MEDIA_TYPES = {"audio", "video"}


def handle_incoming_whatsapp_event(payload: dict):
    from apps.integrations.models import WhatsAppEvent

    event = WhatsAppEvent.objects.create(payload=payload)

    try:
        message = _extract_message(payload)
        if message is None:
            event.error_reason = "Payload sans message exploitable (evenement de statut, etc.)"
            event.save(update_fields=["error_reason"])
            return event

        phone_number = message.get("from")
        project, client = _resolve_project(phone_number)
        event.matched_client = client
        if project is None:
            event.error_reason = (
                f"Aucun client/projet trouve pour le numero {phone_number!r}"
                if client is None
                else "Client trouve mais aucun projet associe"
            )
            event.save(update_fields=["matched_client", "error_reason"])
            return event

        deposit = _create_deposit_from_message(message, project)
        if deposit is None:
            message_type = message.get("type")
            if message_type in _SUPPORTED_MEDIA_TYPES:
                event.error_reason = (
                    f"Echec du telechargement du media ({message_type}) : "
                    "verifier WHATSAPP_ACCESS_TOKEN (token expire ou manquant ?)"
                )
            else:
                event.error_reason = f"Type de message non supporte : {message_type}"
            event.save(update_fields=["matched_client", "error_reason"])
            return event

        event.deposit = deposit
        event.processed = True
        event.save(update_fields=["matched_client", "deposit", "processed"])

        launch_processing_pipeline(deposit.id)

    except Exception as exc:  # noqa: BLE001 - protection deliberee, voir docstring
        event.error_reason = f"Erreur inattendue : {exc}"[:255]
        event.save(update_fields=["error_reason"])

    return event


def _extract_message(payload: dict) -> dict | None:
    """Extrait le premier message utile d'un payload Meta (texte, audio, image ou video)."""
    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        return entry["messages"][0]
    except (KeyError, IndexError, TypeError):
        return None


def _resolve_project(phone_number: str | None):
    """Rattache un message entrant au bon client/projet via son numero de
    telephone (deja normalise au format E.164 a la creation du Client).
    Retourne (project, client) - project peut etre None si aucun projet
    n'existe encore pour ce client (jour 9)."""
    from apps.clients.models import Client

    if not phone_number:
        return None, None

    normalized = phone_number if phone_number.startswith("+") else f"+{phone_number}"
    client = Client.objects.filter(phone_number=normalized).first()
    if client is None:
        return None, None

    project = client.projects.order_by("-created_at").first()
    return project, client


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

    # image, document, contacts, stickers... : reconnu mais pas encore
    # traite par le pipeline IA (voir _SUPPORTED_MEDIA_TYPES ci-dessus).
    return None


def download_whatsapp_media(media_id: str):
    """Telecharge un media WhatsApp en 2 etapes (obligatoire cote API Meta) :
    1) recuperer l'URL temporaire + mime_type a partir du media_id
    2) telecharger le contenu binaire depuis cette URL
    Retourne (bytes, filename, mime_type) ou (None, None, None) en cas d'echec."""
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
    """Verifie la signature HMAC-SHA256 envoyee par Meta dans le header
    'X-Hub-Signature-256' (jour 10). Empeche quiconque d'appeler le webhook
    en se faisant passer pour Meta."""
    import hashlib
    import hmac

    if not settings.WHATSAPP_APP_SECRET:
        # Pas de secret configure : on ne peut pas verifier. Autorise
        # uniquement en developpement (DEBUG=True), jamais en production.
        return bool(settings.DEBUG)

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        settings.WHATSAPP_APP_SECRET.encode(), payload_body, hashlib.sha256
    ).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)
