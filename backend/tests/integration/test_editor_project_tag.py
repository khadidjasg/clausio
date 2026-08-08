import pytest

from apps.clients.models import Client, Project
from apps.editor.models import ActiveDraft


@pytest.fixture
def project(db, user):
    client_obj = Client.objects.create(owner=user, name="Client Acme")
    return Project.objects.create(owner=user, client=client_obj, name="Test Project")


@pytest.fixture
def other_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="other_freelancer_editor", email="othereditor@clausio.dev", password="Test1234pass"
    )


@pytest.fixture
def other_project(db, other_user):
    client_obj = Client.objects.create(owner=other_user, name="Someone else's client")
    return Project.objects.create(
        owner=other_user, client=client_obj, name="Someone else's project"
    )


@pytest.mark.django_db
class TestActiveDraftProjectTag:
    def test_new_draft_has_no_project_by_default(self, authenticated_client):
        response = authenticated_client.put(
            "/api/editor/active/", {"title": "Untitled"}, format="json"
        )
        assert response.status_code == 200
        assert response.data["projectId"] is None

    def test_tagging_a_draft_to_own_project_persists(self, authenticated_client, user, project):
        response = authenticated_client.put(
            "/api/editor/active/",
            {"title": "My draft", "projectId": project.id},
            format="json",
        )
        assert response.status_code == 200
        assert response.data["projectId"] == project.id
        assert ActiveDraft.objects.get(owner=user).project_id == project.id

    def test_reading_the_draft_back_includes_project_tag(self, authenticated_client, project):
        authenticated_client.put(
            "/api/editor/active/", {"title": "My draft", "projectId": project.id}, format="json"
        )
        response = authenticated_client.get("/api/editor/active/")
        assert response.status_code == 200
        assert response.data["projectId"] == project.id

    def test_switching_the_tagged_project_via_patch(self, authenticated_client, user, project):
        authenticated_client.put(
            "/api/editor/active/", {"title": "My draft", "projectId": project.id}, format="json"
        )
        other = Project.objects.create(owner=user, client=project.client, name="Second Project")
        response = authenticated_client.patch(
            "/api/editor/active/", {"projectId": other.id}, format="json"
        )
        assert response.status_code == 200
        assert response.data["projectId"] == other.id

    def test_untagging_a_draft_with_null(self, authenticated_client, project):
        authenticated_client.put(
            "/api/editor/active/", {"title": "My draft", "projectId": project.id}, format="json"
        )
        response = authenticated_client.patch(
            "/api/editor/active/", {"projectId": None}, format="json"
        )
        assert response.status_code == 200
        assert response.data["projectId"] is None

    def test_cannot_tag_a_draft_to_someone_elses_project(self, authenticated_client, other_project):
        response = authenticated_client.put(
            "/api/editor/active/",
            {"title": "My draft", "projectId": other_project.id},
            format="json",
        )
        assert response.status_code == 400
        assert "projectId" in response.data
