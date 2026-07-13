import pytest
from django.conf import settings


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
