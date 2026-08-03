import io
import zipfile
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.clients.models import Client, Project
from apps.deposits.models import Deposit

ANDROID_CHAT = """12/01/2026, 09:15 - Alice: Salut, on se voit toujours pour le projet ?
12/01/2026, 09:17 - Bob: Oui ! On peut se caler a 15h
12/01/2026, 09:22 - Alice: 00000001-AUDIO-2026-01-12-09-22-03.opus (file attached)
12/01/2026, 09:25 - Bob: IMG-20260112-WA0001.jpg (file attached)
"""


def _build_export_zip(media_files=None):
    if media_files is None:
        media_files = {"00000001-AUDIO-2026-01-12-09-22-03.opus": b"fake-audio"}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("_chat.txt", ANDROID_CHAT)
        for name, content in media_files.items():
            archive.writestr(name, content)
    buffer.seek(0)
    return SimpleUploadedFile("export.zip", buffer.read(), content_type="application/zip")


@pytest.fixture(autouse=True)
def _mock_pipeline():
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
        username="autre_freelance_wa", email="autrewa@clausio.dev", password="motdepasse123"
    )


@pytest.mark.django_db
class TestWhatsAppImport:
    def test_import_creates_text_and_audio_deposits(
        self, authenticated_client, project, _mock_pipeline
    ):
        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": project.id, "file": _build_export_zip()},
            format="multipart",
        )
        assert response.status_code == 201
        assert response.data["text_deposits_count"] == 1
        assert response.data["media_deposits_count"] == 1
        assert "IMG-20260112-WA0001.jpg" in response.data["missing_attachments"]

        deposits = Deposit.objects.filter(project=project)
        assert deposits.filter(source_type=Deposit.SourceType.WHATSAPP_EXPORT).count() == 1
        assert deposits.filter(source_type=Deposit.SourceType.AUDIO).count() == 1

        audio_deposit = deposits.get(source_type=Deposit.SourceType.AUDIO)
        assert audio_deposit.file.name != ""

        # Pipeline declenche pour chaque depot cree (1 texte + 1 audio)
        assert _mock_pipeline.call_count == 2

    def test_reports_missing_attachments(self, authenticated_client, project):
        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": project.id, "file": _build_export_zip(media_files={})},
            format="multipart",
        )
        assert response.status_code == 201
        assert "00000001-AUDIO-2026-01-12-09-22-03.opus" in response.data["missing_attachments"]
        assert response.data["media_deposits_count"] == 0

    def test_rejects_non_zip_file(self, authenticated_client, project):
        not_a_zip = SimpleUploadedFile("chat.txt", b"pas un zip", content_type="text/plain")
        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": project.id, "file": not_a_zip},
            format="multipart",
        )
        assert response.status_code == 400
        assert "file" in response.data

    def test_rejects_corrupted_zip(self, authenticated_client, project):
        fake_zip = SimpleUploadedFile(
            "export.zip", b"pas vraiment un zip", content_type="application/zip"
        )
        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": project.id, "file": fake_zip},
            format="multipart",
        )
        assert response.status_code == 400

    def test_requires_authentication(self, api_client, project):
        response = api_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": project.id, "file": _build_export_zip()},
            format="multipart",
        )
        assert response.status_code == 401

    def test_cannot_import_to_another_users_project(self, authenticated_client, other_user):
        other_client = Client.objects.create(owner=other_user, name="Client Autre")
        other_project = Project.objects.create(
            owner=other_user, client=other_client, name="Projet Autre"
        )

        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/",
            {"project": other_project.id, "file": _build_export_zip()},
            format="multipart",
        )
        assert response.status_code == 400
        assert not Deposit.objects.filter(project=other_project).exists()

    def test_requires_project_and_file(self, authenticated_client, project):
        response = authenticated_client.post(
            "/api/deposits/import-whatsapp/", {"project": project.id}, format="multipart"
        )
        assert response.status_code == 400
