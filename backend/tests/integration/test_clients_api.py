import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_create_client_requires_authentication(api_client):
    response = api_client.post("/api/clients/", {"name": "Nouveau client"})
    assert response.status_code == 401


@pytest.mark.django_db
def test_authenticated_user_can_create_and_list_clients(authenticated_client):
    response = authenticated_client.post("/api/clients/", {"name": "Client Acme"})
    assert response.status_code == 201

    response = authenticated_client.get("/api/clients/")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["name"] == "Client Acme"
