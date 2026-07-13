"""Traitement des evenements entrants du webhook WhatsApp Business API (Meta Cloud API)."""


def handle_incoming_whatsapp_event(payload: dict) -> None:
    from apps.integrations.models import WhatsAppEvent

    event = WhatsAppEvent.objects.create(payload=payload)

    message = _extract_message(payload)
    if message is None:
        return

    deposit = _create_deposit_from_message(message)
    if deposit is not None:
        from core.services.pipeline import launch_processing_pipeline

        launch_processing_pipeline(deposit.id)

    event.processed = True
    event.save(update_fields=["processed"])


def _extract_message(payload: dict) -> dict | None:
    """Extrait le premier message utile d'un payload Meta (texte, audio, image ou video)."""
    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        return entry["messages"][0]
    except (KeyError, IndexError):
        return None


def _create_deposit_from_message(message: dict):
    """
    Cree un Deposit a partir du message WhatsApp recu, rattache au bon Client via son numero.
    Implementation simplifiee : a completer selon le format exact retourne par Meta.
    """
    from apps.clients.models import Client
    from apps.deposits.models import Deposit

    phone_number = message.get("from")
    client = Client.objects.filter(phone_number=phone_number).first()
    if client is None or not client.projects.exists():
        return None

    project = client.projects.order_by("-created_at").first()
    message_type = message.get("type", "text")

    if message_type == "text":
        return Deposit.objects.create(
            project=project,
            source_type=Deposit.SourceType.WHATSAPP_LIVE,
            raw_text=message["text"]["body"],
        )
    # audio / video : le media doit d'abord etre telecharge depuis l'API Meta (media id -> URL -> fichier)
    return None
