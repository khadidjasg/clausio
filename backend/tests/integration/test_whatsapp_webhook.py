import hashlib
import hmac
from unittest.mock import patch

import pytest

from apps.clients.models import Client, Project
from apps.deposits.models import Deposit
from apps.integrations.models import WhatsAppEvent


@pytest.mark.django_db
def test_webhook_verification_returns_challenge(api_client, settings):
    settings.WHATSAPP_VERIFY_TOKEN = "token_de_test"
    response = api_client.get(
        "/api/integrations/whatsapp/webhook/",
        {"hub.mode": "subscribe", "hub.verify_token": "token_de_test", "hub.challenge": "1234"},
    )
    assert response.status_code == 200
    assert response.content.decode() == "1234"


@pytest.mark.django_db
def test_webhook_verification_rejects_wrong_token(api_client, settings):
    settings.WHATSAPP_VERIFY_TOKEN = "token_de_test"
    response = api_client.get(
        "/api/integrations/whatsapp/webhook/",
        {"hub.mode": "subscribe", "hub.verify_token": "mauvais_token", "hub.challenge": "1234"},
    )
    assert response.status_code == 403


def _text_payload(phone="+213612345678", body="Bonjour, ou en est le projet ?"):
    return {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {"from": phone, "type": "text", "text": {"body": body}}
                            ]
                        }
                    }
                ]
            }
        ]
    }


def _media_payload(phone="+213612345678", media_type="audio", media_id="wamid.abc123"):
    return {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {"from": phone, "type": media_type, media_type: {"id": media_id}}
                            ]
                        }
                    }
                ]
            }
        ]
    }


@pytest.fixture
def client_with_project(db, user):
    client_obj = Client.objects.create(
        owner=user, name="Client WA", phone_number="+213612345678"
    )
    project = Project.objects.create(owner=user, client=client_obj, name="Projet WA")
    return client_obj, project


@pytest.fixture(autouse=True)
def _mock_pipeline(settings):
    # Django force DEBUG=False pendant les tests (comportement standard).
    # Ces tests ne portent pas sur la signature -> on force un etat neutre
    # et deterministe (secret vide + bypass dev), INDEPENDANT du vrai .env
    # du developpeur (qui peut tres bien contenir un vrai secret Meta en ce
    # moment). TestWebhookSignatureVerification desactive ça explicitement
    # dans chaque test pour verifier le vrai comportement de securite.
    settings.WHATSAPP_APP_SECRET = ""
    settings.DEBUG = True
    with patch("core.services.whatsapp_webhook.launch_processing_pipeline") as mock:
        yield mock


@pytest.mark.django_db
class TestWebhookTextMessage:
    def test_text_message_creates_deposit_on_matched_project(
        self, api_client, client_with_project, _mock_pipeline
    ):
        client_obj, project = client_with_project
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/", _text_payload(), format="json"
        )
        assert response.status_code == 200

        deposit = Deposit.objects.get(project=project)
        assert deposit.source_type == Deposit.SourceType.WHATSAPP_LIVE
        assert deposit.raw_text == "Bonjour, ou en est le projet ?"

        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is True
        assert event.matched_client_id == client_obj.id
        assert event.deposit_id == deposit.id
        _mock_pipeline.assert_called_once_with(deposit.id)

    def test_unknown_phone_number_is_logged_without_crashing(self, api_client):
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _text_payload(phone="+000000000000"),
            format="json",
        )
        assert response.status_code == 200  # toujours 200 cote Meta

        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is False
        assert event.matched_client is None
        assert "Aucun client" in event.error_reason

    def test_client_without_any_project_is_logged(self, api_client, user):
        Client.objects.create(owner=user, name="Sans projet", phone_number="+213699999999")
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _text_payload(phone="+213699999999"),
            format="json",
        )
        assert response.status_code == 200

        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is False
        assert event.matched_client is not None
        assert "aucun projet" in event.error_reason.lower()

    def test_malformed_payload_does_not_crash(self, api_client):
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/", {"n_importe_quoi": True}, format="json"
        )
        assert response.status_code == 200
        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is False


@pytest.mark.django_db
class TestWebhookMediaMessage:
    @patch("core.services.whatsapp_webhook.download_whatsapp_media")
    def test_audio_message_is_downloaded_and_attached(
        self, mock_download, api_client, client_with_project, _mock_pipeline
    ):
        _client_obj, project = client_with_project
        mock_download.return_value = (b"fake-audio-bytes", "wamid.abc123.ogg", "audio/ogg")

        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _media_payload(media_type="audio"),
            format="json",
        )
        assert response.status_code == 200

        deposit = Deposit.objects.get(project=project)
        assert deposit.source_type == Deposit.SourceType.AUDIO
        assert deposit.file.name != ""
        mock_download.assert_called_once_with("wamid.abc123")

    @patch("core.services.whatsapp_webhook.download_whatsapp_media")
    def test_video_message_is_downloaded_and_attached(
        self, mock_download, api_client, client_with_project
    ):
        _client_obj, project = client_with_project
        mock_download.return_value = (b"fake-video-bytes", "wamid.def456.mp4", "video/mp4")

        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _media_payload(media_type="video", media_id="wamid.def456"),
            format="json",
        )
        assert response.status_code == 200
        deposit = Deposit.objects.get(project=project)
        assert deposit.source_type == Deposit.SourceType.VIDEO

    @patch("core.services.whatsapp_webhook.download_whatsapp_media")
    def test_media_download_failure_is_logged_not_crashed(
        self, mock_download, api_client, client_with_project
    ):
        mock_download.return_value = (None, None, None)
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _media_payload(media_type="audio"),
            format="json",
        )
        assert response.status_code == 200
        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is False
        # Message explicite, distinct de "type non supporte" (bug corrige
        # apres un vrai test WhatsApp ou les deux causes etaient confondues)
        assert "echec du telechargement" in event.error_reason.lower()

    def test_image_message_is_acknowledged_but_not_processed(
        self, api_client, client_with_project
    ):
        """Aucun client IA image aujourd'hui : reconnu, journalise, pas de crash."""
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/",
            _media_payload(media_type="image", media_id="wamid.img1"),
            format="json",
        )
        assert response.status_code == 200
        event = WhatsAppEvent.objects.latest("received_at")
        assert event.processed is False
        assert "non supporte" in event.error_reason.lower()


@pytest.mark.django_db
class TestWebhookSignatureVerification:
    def test_missing_secret_allows_in_debug_mode(self, api_client, settings):
        settings.WHATSAPP_APP_SECRET = ""
        settings.DEBUG = True
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/", _text_payload(), format="json"
        )
        assert response.status_code == 200

    def test_missing_secret_blocks_outside_debug_mode(self, api_client, settings):
        settings.WHATSAPP_APP_SECRET = ""
        settings.DEBUG = False
        response = api_client.post(
            "/api/integrations/whatsapp/webhook/", _text_payload(), format="json"
        )
        assert response.status_code == 403

    def test_valid_signature_is_accepted(self, client, settings):
        """Utilise le client Django brut (pas APIClient) pour controler
        precisement le corps brut envoye, necessaire pour calculer la
        signature HMAC exactement comme le fera Meta."""
        import json

        settings.WHATSAPP_APP_SECRET = "mon_secret_meta"
        settings.DEBUG = False
        body = json.dumps(_text_payload()).encode()
        signature = "sha256=" + hmac.new(
            b"mon_secret_meta", body, hashlib.sha256
        ).hexdigest()

        response = client.post(
            "/api/integrations/whatsapp/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256=signature,
        )
        assert response.status_code == 200

    def test_invalid_signature_is_rejected(self, client, settings):
        import json

        settings.WHATSAPP_APP_SECRET = "mon_secret_meta"
        settings.DEBUG = False
        body = json.dumps(_text_payload()).encode()

        response = client.post(
            "/api/integrations/whatsapp/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256="sha256=totalement_faux",
        )
        assert response.status_code == 403

    def test_tampered_body_is_rejected(self, client, settings):
        """La signature est calculee sur le corps original : si le corps
        change en transit (attaque), la signature ne correspond plus."""
        import json

        settings.WHATSAPP_APP_SECRET = "mon_secret_meta"
        settings.DEBUG = False
        original_body = json.dumps(_text_payload()).encode()
        signature = "sha256=" + hmac.new(
            b"mon_secret_meta", original_body, hashlib.sha256
        ).hexdigest()

        tampered_body = json.dumps(_text_payload(body="Message modifie")).encode()
        response = client.post(
            "/api/integrations/whatsapp/webhook/",
            data=tampered_body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256=signature,
        )
        assert response.status_code == 403
