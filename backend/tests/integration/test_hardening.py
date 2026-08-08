import pytest

from apps.clients.models import Client


@pytest.fixture
def other_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="other_freelancer2", email="other2@clausio.dev", password="Test1234pass"
    )


@pytest.mark.django_db
class TestPhoneValidation:
    def test_rejects_invalid_phone_format(self, authenticated_client):
        response = authenticated_client.post(
            "/api/clients/", {"name": "Client A", "phone": "0612345678"}
        )
        assert response.status_code == 400
        assert "phone" in response.data

    def test_accepts_and_normalizes_phone_with_spaces(self, authenticated_client):
        response = authenticated_client.post(
            "/api/clients/", {"name": "Client A", "phone": "+213 612 34 56 78"}
        )
        assert response.status_code == 201
        assert response.data["phone"] == "+213612345678"

    def test_rejects_duplicate_phone_for_same_owner(self, authenticated_client, user):
        Client.objects.create(owner=user, name="Client A", phone_number="+213612345678")

        response = authenticated_client.post(
            "/api/clients/", {"name": "Client B", "phone": "+213612345678"}
        )
        assert response.status_code == 400

    def test_two_different_owners_can_share_a_phone_number(
        self, authenticated_client, other_user
    ):
        """No global collision: only PER-user uniqueness matters."""
        Client.objects.create(owner=other_user, name="Other Client", phone_number="+213612345678")

        response = authenticated_client.post(
            "/api/clients/", {"name": "Client A", "phone": "+213612345678"}
        )
        assert response.status_code == 201


@pytest.mark.django_db
class TestProjectBusinessRules:
    def test_rejects_negative_budget(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client A")
        response = authenticated_client.post(
            "/api/clients/projects/",
            {"clientId": client_obj.id, "name": "Project", "budget": "-100.00"},
        )
        assert response.status_code == 400
        assert "budget" in response.data

    def test_rejects_deadline_in_the_past(self, authenticated_client, user):
        client_obj = Client.objects.create(owner=user, name="Client A")
        response = authenticated_client.post(
            "/api/clients/projects/",
            {"clientId": client_obj.id, "name": "Project", "deadline": "2020-01-01"},
        )
        assert response.status_code == 400
        assert "deadline" in response.data


@pytest.mark.django_db
class TestAuthThrottling:
    def test_login_gets_throttled_after_too_many_attempts(self, api_client):
        # The actual configured rate is "auth": "10/min" (see REST_FRAMEWORK).
        for _ in range(10):
            api_client.post("/api/auth/login/", {"email": "x@x.com", "password": "wrong"})

        response = api_client.post("/api/auth/login/", {"email": "x@x.com", "password": "wrong"})
        assert response.status_code == 429


@pytest.mark.django_db
class TestEmailVerification:
    def test_new_local_account_is_not_verified_by_default(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Test User",
                "email": "unverified@clausio.dev",
                "password": "Test1234pass",
                "confirmPassword": "Test1234pass",
            },
        )
        assert response.status_code == 201

        from django.contrib.auth import get_user_model

        user = get_user_model().objects.get(email="unverified@clausio.dev")
        assert user.email_verified is False
        assert user.email_verification_code is not None

    def test_verify_email_with_valid_code_marks_user_verified(self, api_client):
        from django.contrib.auth import get_user_model

        from apps.accounts.email_verification import send_verification_email

        User = get_user_model()
        user = User.objects.create_user(
            username="to_verify", email="to_verify@clausio.dev", password="Test1234pass"
        )
        code = send_verification_email(user)

        response = api_client.post(
            "/api/auth/verify-email/", {"email": user.email, "code": code}
        )
        assert response.status_code == 200

        user.refresh_from_db()
        assert user.email_verified is True
        assert user.email_verification_code is None  # code consumed, cannot be reused

    def test_verify_email_with_wrong_code_is_rejected(self, api_client):
        from django.contrib.auth import get_user_model

        from apps.accounts.email_verification import send_verification_email

        User = get_user_model()
        user = User.objects.create_user(
            username="wrongcode", email="wrongcode@clausio.dev", password="Test1234pass"
        )
        send_verification_email(user)

        response = api_client.post(
            "/api/auth/verify-email/", {"email": user.email, "code": "000000"}
        )
        assert response.status_code == 400
        user.refresh_from_db()
        assert user.email_verified is False

    def test_verify_email_with_expired_code_is_rejected(self, api_client):
        from datetime import timedelta

        from django.contrib.auth import get_user_model
        from django.utils import timezone

        from apps.accounts.email_verification import send_verification_email

        User = get_user_model()
        user = User.objects.create_user(
            username="expiredcode", email="expiredcode@clausio.dev", password="Test1234pass"
        )
        code = send_verification_email(user)
        # Simulate expiration (5 minutes elapsed)
        user.email_verification_code_expires_at = timezone.now() - timedelta(seconds=1)
        user.save(update_fields=["email_verification_code_expires_at"])

        response = api_client.post(
            "/api/auth/verify-email/", {"email": user.email, "code": code}
        )
        assert response.status_code == 400

    def test_unverified_user_cannot_login(self, api_client):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        unverified = User.objects.create_user(
            username="unverified", email="unverified2@clausio.dev", password="Test1234pass"
        )
        assert unverified.email_verified is False

        response = api_client.post(
            "/api/auth/login/", {"email": unverified.email, "password": "Test1234pass"}
        )
        assert response.status_code == 403
        assert response.data["code"] == "email_not_verified"

    def test_wrong_password_is_checked_before_verification_status(self, api_client):
        """Never reveal verification status to someone with the wrong
        password (avoids confirming that an account exists and its state)."""
        from django.contrib.auth import get_user_model

        User = get_user_model()
        unverified = User.objects.create_user(
            username="unverified3", email="unverified3@clausio.dev", password="Test1234pass"
        )
        response = api_client.post(
            "/api/auth/login/", {"email": unverified.email, "password": "wrong_password"}
        )
        assert response.status_code == 401  # not 403: the password is checked first

    def test_user_can_login_after_verifying_email(self, api_client):
        from django.contrib.auth import get_user_model

        from apps.accounts.email_verification import send_verification_email

        User = get_user_model()
        newly_registered = User.objects.create_user(
            username="justverified", email="justverified@clausio.dev", password="Test1234pass"
        )
        code = send_verification_email(newly_registered)
        api_client.post("/api/auth/verify-email/", {"email": newly_registered.email, "code": code})

        response = api_client.post(
            "/api/auth/login/",
            {"email": newly_registered.email, "password": "Test1234pass"},
        )
        assert response.status_code == 200
        assert "access" in response.data

    def test_oauth_accounts_are_never_blocked(self, api_client, settings):
        """Google/GitHub already verify the email themselves: never blocking."""
        from unittest.mock import patch

        settings.GOOGLE_OAUTH_CLIENT_ID = "fake-client-id"
        with patch("apps.accounts.social_auth.google_id_token.verify_oauth2_token") as mock_verify:
            mock_verify.return_value = {
                "email": "oauth@gmail.com",
                "email_verified": True,
                "name": "OAuth User",
            }
            response = api_client.post("/api/auth/google/", {"id_token": "fake"})
        assert response.status_code == 201

        from django.contrib.auth import get_user_model

        oauth_user = get_user_model().objects.get(email="oauth@gmail.com")
        assert oauth_user.email_verified is True


@pytest.mark.django_db
class TestResendVerification:
    def test_resend_for_existing_unverified_user_sends_email(self, api_client, mailoutbox):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_user(
            username="toresend", email="toresend@clausio.dev", password="Test1234pass"
        )

        response = api_client.post(
            "/api/auth/resend-verification/", {"email": "toresend@clausio.dev"}
        )
        assert response.status_code == 200
        assert len(mailoutbox) == 1

    def test_resend_for_unknown_email_returns_generic_message(self, api_client, mailoutbox):
        """Anti enumeration: same response, same status code, whether the account exists or not."""
        response = api_client.post(
            "/api/auth/resend-verification/", {"email": "totally-unknown@clausio.dev"}
        )
        assert response.status_code == 200
        assert len(mailoutbox) == 0

    def test_resend_for_already_verified_user_does_not_send(
        self, api_client, user, mailoutbox
    ):
        response = api_client.post("/api/auth/resend-verification/", {"email": user.email})
        assert response.status_code == 200
        assert len(mailoutbox) == 0
