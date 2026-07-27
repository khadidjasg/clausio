import pytest

from apps.clients.models import Client, Project


@pytest.fixture
def other_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="autre_freelance", email="autre@clausio.dev", password="motdepasse123"
    )


@pytest.fixture
def other_authenticated_client(other_user):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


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


@pytest.mark.django_db
class TestClientAuthorization:
    def test_user_cannot_see_another_users_clients(
        self, authenticated_client, other_authenticated_client
    ):
        authenticated_client.post("/api/clients/", {"name": "Client de A"})

        response = other_authenticated_client.get("/api/clients/")
        assert response.status_code == 200
        assert response.data["count"] == 0

    def test_user_cannot_retrieve_another_users_client_by_id(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client privé")

        response = other_authenticated_client.get(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 404

    def test_user_cannot_update_another_users_client(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client privé")

        response = other_authenticated_client.patch(
            f"/api/clients/{client_obj.id}/", {"name": "Piraté"}
        )
        assert response.status_code == 404
        client_obj.refresh_from_db()
        assert client_obj.name == "Client privé"

    def test_user_cannot_delete_another_users_client(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client privé")

        response = other_authenticated_client.delete(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 404
        assert Client.objects.filter(id=client_obj.id).exists()

    def test_owner_can_update_and_delete_own_client(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client à modifier")

        response = authenticated_client.patch(
            f"/api/clients/{client_obj.id}/", {"name": "Client renommé"}
        )
        assert response.status_code == 200
        assert response.data["name"] == "Client renommé"

        response = authenticated_client.delete(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 204
        assert not Client.objects.filter(id=client_obj.id).exists()


@pytest.mark.django_db
class TestProjectAuthorization:
    def test_create_project_requires_authentication(self, api_client):
        response = api_client.post("/api/clients/projects/", {"title": "Projet"})
        assert response.status_code == 401

    def test_authenticated_user_can_create_and_list_projects(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client Acme")

        response = authenticated_client.post(
            "/api/clients/projects/", {"client": client_obj.id, "title": "Site vitrine"}
        )
        assert response.status_code == 201
        assert response.data["status"] == "draft"

        response = authenticated_client.get("/api/clients/projects/")
        assert response.status_code == 200
        assert response.data["count"] == 1

    def test_user_cannot_attach_project_to_another_users_client(
        self, authenticated_client, user, other_user
    ):
        """Regression test : empêche l'IDOR sur Project.client."""
        client_of_other = Client.objects.create(owner=other_user, name="Client d'un autre")

        response = authenticated_client.post(
            "/api/clients/projects/",
            {"client": client_of_other.id, "title": "Projet frauduleux"},
        )
        assert response.status_code == 400
        assert not Project.objects.filter(title="Projet frauduleux").exists()

    def test_user_cannot_see_another_users_projects(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client Acme")
        Project.objects.create(owner=user, client=client_obj, title="Projet privé")

        response = other_authenticated_client.get("/api/clients/projects/")
        assert response.status_code == 200
        assert response.data["count"] == 0

    def test_user_cannot_update_or_delete_another_users_project(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client Acme")
        project = Project.objects.create(owner=user, client=client_obj, title="Projet privé")

        response = other_authenticated_client.patch(
            f"/api/clients/projects/{project.id}/", {"title": "Piraté"}
        )
        assert response.status_code == 404

        response = other_authenticated_client.delete(f"/api/clients/projects/{project.id}/")
        assert response.status_code == 404
        assert Project.objects.filter(id=project.id).exists()
