import pytest

from apps.clients.models import Client, Project


@pytest.fixture
def other_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="other_freelancer", email="other@clausio.dev", password="Test1234pass"
    )


@pytest.fixture
def other_authenticated_client(other_user):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


@pytest.mark.django_db
def test_create_client_requires_authentication(api_client):
    response = api_client.post("/api/clients/", {"name": "New client"})
    assert response.status_code == 401


@pytest.mark.django_db
def test_authenticated_user_can_create_and_list_clients(authenticated_client):
    response = authenticated_client.post(
        "/api/clients/", {"name": "Client Acme", "email": "contact@acme.com"}
    )
    assert response.status_code == 201
    assert response.data["initials"] == "CA"
    assert response.data["avatarColor"].startswith("#")
    assert response.data["projectsCount"] == 0

    response = authenticated_client.get("/api/clients/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["name"] == "Client Acme"


@pytest.mark.django_db
class TestClientAuthorization:
    def test_user_cannot_see_another_users_clients(
        self, authenticated_client, other_authenticated_client
    ):
        authenticated_client.post("/api/clients/", {"name": "Client of A"})

        response = other_authenticated_client.get("/api/clients/")
        assert response.status_code == 200
        assert len(response.data) == 0

    def test_user_cannot_retrieve_another_users_client_by_id(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Private client")

        response = other_authenticated_client.get(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 404

    def test_user_cannot_update_another_users_client(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Private client")

        response = other_authenticated_client.patch(
            f"/api/clients/{client_obj.id}/", {"name": "Hacked"}
        )
        assert response.status_code == 404
        client_obj.refresh_from_db()
        assert client_obj.name == "Private client"

    def test_user_cannot_delete_another_users_client(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Private client")

        response = other_authenticated_client.delete(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 404
        assert Client.objects.filter(id=client_obj.id).exists()

    def test_owner_can_update_and_delete_own_client(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client to rename")

        response = authenticated_client.patch(
            f"/api/clients/{client_obj.id}/", {"name": "Renamed client"}
        )
        assert response.status_code == 200
        assert response.data["name"] == "Renamed client"

        response = authenticated_client.delete(f"/api/clients/{client_obj.id}/")
        assert response.status_code == 204
        assert not Client.objects.filter(id=client_obj.id).exists()

    def test_projects_count_reflects_related_projects(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client Acme")
        Project.objects.create(owner=user, client=client_obj, name="Project 1")
        Project.objects.create(owner=user, client=client_obj, name="Project 2")

        response = authenticated_client.get(f"/api/clients/{client_obj.id}/")
        assert response.data["projectsCount"] == 2
        assert len(response.data["projectIds"]) == 2


@pytest.mark.django_db
class TestProjectAuthorization:
    def test_create_project_requires_authentication(self, api_client):
        response = api_client.post("/api/clients/projects/", {"name": "Project"})
        assert response.status_code == 401

    def test_authenticated_user_can_create_and_list_projects(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client Acme")

        response = authenticated_client.post(
            "/api/clients/projects/", {"clientId": client_obj.id, "name": "Showcase site"}
        )
        assert response.status_code == 201
        assert response.data["status"] == "Draft"
        assert response.data["source"] == "Manual"
        assert response.data["progress"] == 25
        assert response.data["clientName"] == "Client Acme"
        assert response.data["clientColor"].startswith("#")

        response = authenticated_client.get("/api/clients/projects/")
        assert response.status_code == 200
        assert len(response.data) == 1

    def test_user_cannot_attach_project_to_another_users_client(
        self, authenticated_client, user, other_user
    ):
        """Regression test: prevents IDOR on Project.clientId."""
        client_of_other = Client.objects.create(owner=other_user, name="Another user's client")

        response = authenticated_client.post(
            "/api/clients/projects/",
            {"clientId": client_of_other.id, "name": "Fraudulent project"},
        )
        assert response.status_code == 400
        assert not Project.objects.filter(name="Fraudulent project").exists()

    def test_user_cannot_see_another_users_projects(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client Acme")
        Project.objects.create(owner=user, client=client_obj, name="Private project")

        response = other_authenticated_client.get("/api/clients/projects/")
        assert response.status_code == 200
        assert len(response.data) == 0

    def test_user_cannot_update_or_delete_another_users_project(
        self, authenticated_client, other_authenticated_client, user
    ):
        client_obj = Client.objects.create(owner=user, name="Client Acme")
        project = Project.objects.create(owner=user, client=client_obj, name="Private project")

        response = other_authenticated_client.patch(
            f"/api/clients/projects/{project.id}/", {"name": "Hacked"}
        )
        assert response.status_code == 404

        response = other_authenticated_client.delete(f"/api/clients/projects/{project.id}/")
        assert response.status_code == 404
        assert Project.objects.filter(id=project.id).exists()

    def test_project_extra_fields_are_stored(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client Acme")

        response = authenticated_client.post(
            "/api/clients/projects/",
            {
                "clientId": client_obj.id,
                "name": "Site redesign",
                "description": "Complete redesign of the showcase site",
                "budget": "1500.00",
                "deadline": "2026-09-01",
                "tags": ["web", "urgent"],
                "source": "Meeting Audio",
            },
            format="json",
        )
        assert response.status_code == 201
        assert response.data["description"] == "Complete redesign of the showcase site"
        assert response.data["budget"] == "1500.00"
        assert response.data["deadline"] == "2026-09-01"
        assert response.data["tags"] == ["web", "urgent"]
        assert response.data["source"] == "Meeting Audio"


@pytest.mark.django_db
class TestClientSearch:
    def test_search_matches_name(self, authenticated_client, user):
        Client.objects.create(owner=user, name="Acme Corp")
        Client.objects.create(owner=user, name="Beta SARL")

        response = authenticated_client.get("/api/clients/?search=acme")
        assert len(response.data) == 1
        assert response.data[0]["name"] == "Acme Corp"

    def test_search_matches_email(self, authenticated_client, user):
        Client.objects.create(owner=user, name="Client A", email="contact@beta.io")
        Client.objects.create(owner=user, name="Client B", email="hello@autre.com")

        response = authenticated_client.get("/api/clients/?search=beta.io")
        assert len(response.data) == 1

    def test_search_never_leaks_other_users_clients(
        self, authenticated_client, other_authenticated_client, other_user
    ):
        Client.objects.create(owner=other_user, name="Acme Corp Secret")

        response = authenticated_client.get("/api/clients/?search=acme")
        assert len(response.data) == 0

    def test_ordering_by_name(self, authenticated_client, user):
        Client.objects.create(owner=user, name="Zebra Inc")
        Client.objects.create(owner=user, name="Alpha Inc")

        response = authenticated_client.get("/api/clients/?ordering=name")
        names = [c["name"] for c in response.data]
        assert names == ["Alpha Inc", "Zebra Inc"]


@pytest.mark.django_db
class TestProjectFiltering:
    def test_filter_by_status(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client A")
        Project.objects.create(owner=user, client=client_obj, name="P1", status="Draft")
        Project.objects.create(owner=user, client=client_obj, name="P2", status="Completed")

        response = authenticated_client.get("/api/clients/projects/?status=Completed")
        assert len(response.data) == 1
        assert response.data[0]["name"] == "P2"

    def test_filter_by_client_id(self, authenticated_client, user):
        client_a = Client.objects.create(owner=user, name="Client A")
        client_b = Client.objects.create(owner=user, name="Client B")
        Project.objects.create(owner=user, client=client_a, name="P1")
        Project.objects.create(owner=user, client=client_b, name="P2")

        response = authenticated_client.get(f"/api/clients/projects/?clientId={client_a.id}")
        assert len(response.data) == 1
        assert response.data[0]["name"] == "P1"

    def test_combined_filters(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client A")
        Project.objects.create(
            owner=user, client=client_obj, name="P1", status="Draft", source="Manual"
        )
        Project.objects.create(
            owner=user, client=client_obj, name="P2", status="Draft", source="WhatsApp"
        )

        response = authenticated_client.get(
            "/api/clients/projects/?status=Draft&source=WhatsApp"
        )
        assert len(response.data) == 1
        assert response.data[0]["name"] == "P2"

    def test_search_matches_project_name(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client A")
        Project.objects.create(owner=user, client=client_obj, name="Showcase site")
        Project.objects.create(owner=user, client=client_obj, name="Mobile app")

        response = authenticated_client.get("/api/clients/projects/?search=showcase")
        assert len(response.data) == 1
