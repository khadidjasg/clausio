from unittest.mock import Mock, patch

import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestGoogleAuth:
    @patch("apps.accounts.social_auth.google_id_token.verify_oauth2_token")
    def test_creates_new_user_on_first_login(self, mock_verify, api_client, settings):
        settings.GOOGLE_OAUTH_CLIENT_ID = "fake-client-id"
        mock_verify.return_value = {
            "email": "khadidja@gmail.com",
            "email_verified": True,
            "name": "Khadidja Seghiri",
        }

        response = api_client.post("/api/auth/google/", {"id_token": "fake-token"})
        assert response.status_code == 201
        assert response.data["created"] is True
        assert "access" in response.data
        assert response.data["user"]["email"] == "khadidja@gmail.com"

        user = User.objects.get(email="khadidja@gmail.com")
        assert user.auth_provider == "google"
        assert not user.has_usable_password()

    @patch("apps.accounts.social_auth.google_id_token.verify_oauth2_token")
    def test_logs_in_existing_user_without_duplicating(self, mock_verify, api_client, settings):
        settings.GOOGLE_OAUTH_CLIENT_ID = "fake-client-id"
        User.objects.create_user(
            username="khadidja", email="khadidja@gmail.com", password="motdepasse123"
        )
        mock_verify.return_value = {
            "email": "khadidja@gmail.com",
            "email_verified": True,
            "name": "Khadidja Seghiri",
        }

        response = api_client.post("/api/auth/google/", {"id_token": "fake-token"})
        assert response.status_code == 200
        assert response.data["created"] is False
        assert User.objects.filter(email__iexact="khadidja@gmail.com").count() == 1

    @patch("apps.accounts.social_auth.google_id_token.verify_oauth2_token")
    def test_rejects_unverified_email(self, mock_verify, api_client, settings):
        settings.GOOGLE_OAUTH_CLIENT_ID = "fake-client-id"
        mock_verify.return_value = {"email": "faux@gmail.com", "email_verified": False}

        response = api_client.post("/api/auth/google/", {"id_token": "fake-token"})
        assert response.status_code == 401

    @patch("apps.accounts.social_auth.google_id_token.verify_oauth2_token")
    def test_rejects_invalid_token(self, mock_verify, api_client, settings):
        settings.GOOGLE_OAUTH_CLIENT_ID = "fake-client-id"
        mock_verify.side_effect = ValueError("Token expired")

        response = api_client.post("/api/auth/google/", {"id_token": "token-invalide"})
        assert response.status_code == 401


@pytest.mark.django_db
class TestGithubAuth:
    @patch("apps.accounts.social_auth.requests.get")
    @patch("apps.accounts.social_auth.requests.post")
    def test_creates_new_user_on_first_login(
        self, mock_post, mock_get, api_client, settings
    ):
        settings.GITHUB_OAUTH_CLIENT_ID = "fake-id"
        settings.GITHUB_OAUTH_CLIENT_SECRET = "fake-secret"

        mock_post.return_value = Mock(json=lambda: {"access_token": "gho_fake"})
        profile_resp = Mock(status_code=200, json=lambda: {"name": "Khadidja", "login": "khadidja"})
        emails_resp = Mock(
            status_code=200,
            json=lambda: [
                {
                    "email": "khadidja@users.noreply.github.com",
                    "verified": True,
                    "primary": True,
                }
            ],
        )
        mock_get.side_effect = [profile_resp, emails_resp]

        response = api_client.post("/api/auth/github/", {"code": "fake-code"})
        assert response.status_code == 201
        assert response.data["created"] is True

        user = User.objects.get(email="khadidja@users.noreply.github.com")
        assert user.auth_provider == "github"

    @patch("apps.accounts.social_auth.requests.get")
    @patch("apps.accounts.social_auth.requests.post")
    def test_rejects_when_no_verified_email(self, mock_post, mock_get, api_client, settings):
        settings.GITHUB_OAUTH_CLIENT_ID = "fake-id"
        settings.GITHUB_OAUTH_CLIENT_SECRET = "fake-secret"

        mock_post.return_value = Mock(json=lambda: {"access_token": "gho_fake"})
        profile_resp = Mock(status_code=200, json=lambda: {"name": "Test", "login": "test"})
        emails_resp = Mock(
            status_code=200,
            json=lambda: [{"email": "x@y.com", "verified": False, "primary": True}],
        )
        mock_get.side_effect = [profile_resp, emails_resp]

        response = api_client.post("/api/auth/github/", {"code": "fake-code"})
        assert response.status_code == 401

    @patch("apps.accounts.social_auth.requests.post")
    def test_rejects_invalid_code(self, mock_post, api_client, settings):
        settings.GITHUB_OAUTH_CLIENT_ID = "fake-id"
        settings.GITHUB_OAUTH_CLIENT_SECRET = "fake-secret"
        mock_post.return_value = Mock(
            json=lambda: {"error_description": "Le code fourni a expire."}
        )

        response = api_client.post("/api/auth/github/", {"code": "code-expire"})
        assert response.status_code == 401

    def test_rejects_when_server_not_configured(self, api_client, settings):
        settings.GITHUB_OAUTH_CLIENT_ID = ""
        settings.GITHUB_OAUTH_CLIENT_SECRET = ""

        response = api_client.post("/api/auth/github/", {"code": "peu-importe"})
        assert response.status_code == 400
