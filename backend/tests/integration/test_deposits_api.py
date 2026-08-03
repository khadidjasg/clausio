from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.clients.models import Client, Project
from apps.deposits.models import Deposit


@pytest.fixture(autouse=True)
def _mock_pipeline():
    """La creation d'un depot declenche normalement Celery (.delay(), qui a
    besoin d'un vrai broker Redis). En test, on isole cette dependance
    externe : on verifie seulement qu'elle est appelee, pas qu'elle marche
    reellement (ca, c'est le rayon de la Personne 2 / pipeline IA)."""
    with patch("apps.deposits.views.launch_processing_pipeline") as mock:
        yield mock


@pytest.fixture
def project(db, user):
    client_obj = Client.objects.create(owner=user, name="Client Acme")
    return Project.objects.create(owner=user, client=client_obj, name="Projet Test")


@pytest.fixture
def other_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="autre_freelance_dep", email="autredep@clausio.dev", password="motdepasse123"
    )


@pytest.fixture
def other_authenticated_client(other_user):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user=other_user)
    return client


def _audio_file(name="reunion.mp3", size=1024, content_type="audio/mpeg"):
    return SimpleUploadedFile(name, b"x" * size, content_type=content_type)


def _video_file(name="reunion.mp4", size=1024, content_type="video/mp4"):
    return SimpleUploadedFile(name, b"x" * size, content_type=content_type)


@pytest.mark.django_db
class TestDepositUpload:
    def test_upload_valid_audio_succeeds(self, authenticated_client, project, _mock_pipeline):
        response = authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": _audio_file()},
            format="multipart",
        )
        assert response.status_code == 201
        assert response.data["status"] == "pending"
        _mock_pipeline.assert_called_once()

    def test_upload_valid_video_succeeds(self, authenticated_client, project, _mock_pipeline):
        response = authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "video", "file": _video_file()},
            format="multipart",
        )
        assert response.status_code == 201

    def test_rejects_unsupported_file_type(self, authenticated_client, project):
        bad_file = SimpleUploadedFile(
            "virus.exe", b"x" * 100, content_type="application/x-msdownload"
        )
        response = authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": bad_file},
            format="multipart",
        )
        assert response.status_code == 400
        assert "file" in response.data

    def test_rejects_video_extension_for_audio_source_type(self, authenticated_client, project):
        response = authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": _video_file()},
            format="multipart",
        )
        assert response.status_code == 400

    def test_rejects_audio_deposit_without_file(self, authenticated_client, project):
        response = authenticated_client.post(
            "/api/deposits/", {"project": project.id, "source_type": "audio"}, format="multipart"
        )
        assert response.status_code == 400
        assert "file" in response.data

    def test_rejects_file_over_size_limit(self, authenticated_client, project):
        from apps.deposits.serializers import MAX_AUDIO_SIZE

        oversized = _audio_file(size=MAX_AUDIO_SIZE + 1)
        response = authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": oversized},
            format="multipart",
        )
        assert response.status_code == 400
        assert "file" in response.data

    def test_upload_requires_authentication(self, api_client, project):
        response = api_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": _audio_file()},
            format="multipart",
        )
        assert response.status_code == 401


@pytest.mark.django_db
class TestDepositAuthorization:
    def test_cannot_upload_to_another_users_project(
        self, authenticated_client, other_user, other_authenticated_client
    ):
        from apps.clients.models import Client as ClientModel

        other_client = ClientModel.objects.create(owner=other_user, name="Client Autre")
        other_project = Project.objects.create(
            owner=other_user, client=other_client, name="Projet Autre"
        )

        response = authenticated_client.post(
            "/api/deposits/",
            {"project": other_project.id, "source_type": "audio", "file": _audio_file()},
            format="multipart",
        )
        assert response.status_code == 400
        assert not Deposit.objects.filter(project=other_project).exists()

    def test_cannot_see_another_users_deposits(
        self, authenticated_client, other_authenticated_client, project, _mock_pipeline
    ):
        authenticated_client.post(
            "/api/deposits/",
            {"project": project.id, "source_type": "audio", "file": _audio_file()},
            format="multipart",
        )

        response = other_authenticated_client.get("/api/deposits/")
        assert response.data["count"] == 0

    def test_transcript_and_status_are_read_only(
        self, authenticated_client, project, _mock_pipeline
    ):
        response = authenticated_client.post(
            "/api/deposits/",
            {
                "project": project.id,
                "source_type": "audio",
                "file": _audio_file(),
                "status": "transcribed",
                "transcript": "Injection tentative",
            },
            format="multipart",
        )
        assert response.status_code == 201
        assert response.data["status"] == "pending"  # ignore la valeur envoyee
        assert response.data["transcript"] == ""
