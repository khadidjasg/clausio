from datetime import timedelta

import pytest
from django.utils import timezone


@pytest.mark.django_db
class TestForgotPassword:
    def test_existing_user_receives_reset_code(self, api_client, user, mailoutbox):
        response = api_client.post("/api/auth/forgot-password/", {"email": user.email})
        assert response.status_code == 200
        assert len(mailoutbox) == 1

        user.refresh_from_db()
        assert user.password_reset_code is not None

    def test_unknown_email_returns_generic_message_no_email_sent(self, api_client, mailoutbox):
        response = api_client.post(
            "/api/auth/forgot-password/", {"email": "inconnu-total@clausio.dev"}
        )
        assert response.status_code == 200
        assert len(mailoutbox) == 0

    def test_oauth_only_account_does_not_receive_reset_code(self, api_client, mailoutbox):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        oauth_user = User.objects.create_user(
            username="oauthuser",
            email="oauth@clausio.dev",
            auth_provider=User.AuthProvider.GOOGLE,
        )
        response = api_client.post("/api/auth/forgot-password/", {"email": oauth_user.email})
        assert response.status_code == 200
        assert len(mailoutbox) == 0


@pytest.mark.django_db
class TestResetPassword:
    def test_valid_code_changes_password(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)

        response = api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": code,
                "newPassword": "nouveaumotdepasse123",
                "confirmNewPassword": "nouveaumotdepasse123",
            },
        )
        assert response.status_code == 200

        user.refresh_from_db()
        assert user.check_password("nouveaumotdepasse123")

    def test_can_login_with_new_password_after_reset(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)
        api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": code,
                "newPassword": "nouveaumotdepasse123",
                "confirmNewPassword": "nouveaumotdepasse123",
            },
        )

        response = api_client.post(
            "/api/auth/login/", {"email": user.email, "password": "nouveaumotdepasse123"}
        )
        assert response.status_code == 200

    def test_wrong_code_is_rejected(self, api_client, user):
        response = api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": "000000",
                "newPassword": "nouveaumotdepasse123",
                "confirmNewPassword": "nouveaumotdepasse123",
            },
        )
        assert response.status_code == 400

    def test_expired_code_is_rejected(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)
        user.password_reset_code_expires_at = timezone.now() - timedelta(seconds=1)
        user.save(update_fields=["password_reset_code_expires_at"])

        response = api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": code,
                "newPassword": "nouveaumotdepasse123",
                "confirmNewPassword": "nouveaumotdepasse123",
            },
        )
        assert response.status_code == 400

    def test_mismatched_passwords_rejected(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)
        response = api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": code,
                "newPassword": "nouveaumotdepasse123",
                "confirmNewPassword": "autrechose123",
            },
        )
        assert response.status_code == 400
        assert "confirmNewPassword" in response.data

    def test_weak_new_password_rejected(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)
        response = api_client.post(
            "/api/auth/reset-password/",
            {
                "email": user.email,
                "code": code,
                "newPassword": "12345678",
                "confirmNewPassword": "12345678",
            },
        )
        assert response.status_code == 400
        assert "newPassword" in response.data

    def test_code_cannot_be_reused(self, api_client, user):
        from apps.accounts.email_verification import send_password_reset_email

        code = send_password_reset_email(user)
        payload = {
            "email": user.email,
            "code": code,
            "newPassword": "nouveaumotdepasse123",
            "confirmNewPassword": "nouveaumotdepasse123",
        }
        first = api_client.post("/api/auth/reset-password/", payload)
        assert first.status_code == 200

        second = api_client.post("/api/auth/reset-password/", payload)
        assert second.status_code == 400


@pytest.mark.django_db
class TestRememberMe:
    def test_login_without_remember_me_gives_short_lived_refresh(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/", {"email": user.email, "password": "motdepasse123"}
        )
        assert response.status_code == 200
        self._assert_refresh_lifetime_days(response.data["refresh"], expected_days=1)

    def test_login_with_remember_me_gives_long_lived_refresh(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "motdepasse123", "rememberMe": True},
        )
        assert response.status_code == 200
        self._assert_refresh_lifetime_days(response.data["refresh"], expected_days=30)

    @staticmethod
    def _assert_refresh_lifetime_days(token_str, expected_days):
        from rest_framework_simplejwt.tokens import RefreshToken

        token = RefreshToken(token_str)
        lifetime_seconds = token["exp"] - token["iat"]
        lifetime_days = round(lifetime_seconds / 86400)
        assert lifetime_days == expected_days
