import pytest


@pytest.mark.django_db
class TestRegister:
    def test_register_creates_user_and_hashes_password(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Amine Freelancer",
                "email": "new@clausio.dev",
                "password": "Test1234pass",
                "confirmPassword": "Test1234pass",
                "company": "Studio Test",
            },
        )
        assert response.status_code == 201
        assert "password" not in response.data
        assert response.data["fullName"] == "Amine Freelancer"

        from django.contrib.auth import get_user_model

        user = get_user_model().objects.get(email="new@clausio.dev")
        assert user.check_password("Test1234pass")
        # The technical username is auto-generated, never provided by the frontend
        assert user.username

    def test_register_rejects_mismatched_passwords(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Test User",
                "email": "mismatch@clausio.dev",
                "password": "Test1234pass",
                "confirmPassword": "somethingelse123",
            },
        )
        assert response.status_code == 400
        assert "confirmPassword" in response.data

    def test_register_rejects_weak_password(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Weak User",
                "email": "weak@clausio.dev",
                "password": "12345678",
                "confirmPassword": "12345678",
            },
        )
        assert response.status_code == 400
        assert "password" in response.data

    def test_register_rejects_duplicate_email(self, api_client, user):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Other Name",
                "email": user.email,
                "password": "Test1234pass",
                "confirmPassword": "Test1234pass",
            },
        )
        assert response.status_code == 400
        assert "email" in response.data

    def test_register_rejects_missing_full_name(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "email": "no-name@clausio.dev",
                "password": "Test1234pass",
                "confirmPassword": "Test1234pass",
            },
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_with_valid_credentials_returns_tokens(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "Test1234pass"},
        )
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_with_wrong_password_is_rejected(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong_password"},
        )
        assert response.status_code == 401

    def test_login_with_unknown_email_is_rejected(self, api_client):
        response = api_client.post(
            "/api/auth/login/",
            {"email": "unknown@clausio.dev", "password": "whatever123"},
        )
        assert response.status_code == 401


@pytest.mark.django_db
class TestTokenRefresh:
    def test_refresh_with_valid_token_returns_new_access(self, api_client, user):
        login = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "Test1234pass"},
        )
        refresh_token = login.data["refresh"]

        response = api_client.post("/api/auth/refresh/", {"refresh": refresh_token})
        assert response.status_code == 200
        assert "access" in response.data

    def test_refresh_with_invalid_token_is_rejected(self, api_client):
        response = api_client.post("/api/auth/refresh/", {"refresh": "invalid-token"})
        assert response.status_code == 401


@pytest.mark.django_db
class TestMe:
    def test_me_requires_authentication(self, api_client):
        response = api_client.get("/api/auth/me/")
        assert response.status_code == 401

    def test_authenticated_user_can_read_own_profile(self, authenticated_client, user):
        response = authenticated_client.get("/api/auth/me/")
        assert response.status_code == 200
        assert response.data["email"] == user.email

    def test_authenticated_user_can_update_own_profile(self, authenticated_client):
        response = authenticated_client.patch("/api/auth/me/", {"company": "New Agency"})
        assert response.status_code == 200
        assert response.data["company"] == "New Agency"

    def test_me_exposes_auth_provider(self, authenticated_client):
        response = authenticated_client.get("/api/auth/me/")
        assert response.status_code == 200
        assert response.data["authProvider"] == "local"


@pytest.mark.django_db
class TestChangePassword:
    def test_requires_authentication(self, api_client):
        response = api_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "Test1234pass",
                "newPassword": "NewPass1234",
                "confirmNewPassword": "NewPass1234",
            },
        )
        assert response.status_code == 401

    def test_changes_password_with_correct_current_password(self, authenticated_client, user):
        response = authenticated_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "Test1234pass",
                "newPassword": "NewPass1234",
                "confirmNewPassword": "NewPass1234",
            },
        )
        assert response.status_code == 200
        user.refresh_from_db()
        assert user.check_password("NewPass1234")

    def test_rejects_wrong_current_password(self, authenticated_client):
        response = authenticated_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "wrong_password",
                "newPassword": "NewPass1234",
                "confirmNewPassword": "NewPass1234",
            },
        )
        assert response.status_code == 400
        assert "currentPassword" in response.data

    def test_rejects_mismatched_new_passwords(self, authenticated_client):
        response = authenticated_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "Test1234pass",
                "newPassword": "NewPass1234",
                "confirmNewPassword": "somethingelse123",
            },
        )
        assert response.status_code == 400
        assert "confirmNewPassword" in response.data

    def test_rejects_weak_new_password(self, authenticated_client):
        response = authenticated_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "Test1234pass",
                "newPassword": "12345678",
                "confirmNewPassword": "12345678",
            },
        )
        assert response.status_code == 400
        assert "newPassword" in response.data

    def test_rejects_for_google_account(self, api_client):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        google_user = User.objects.create_user(
            username="google_freelancer",
            email="google@clausio.dev",
            auth_provider=User.AuthProvider.GOOGLE,
            email_verified=True,
        )
        api_client.force_authenticate(user=google_user)

        response = api_client.post(
            "/api/auth/change-password/",
            {
                "currentPassword": "whatever",
                "newPassword": "NewPass1234",
                "confirmNewPassword": "NewPass1234",
            },
        )
        assert response.status_code == 400
        assert "Google" in response.data["detail"]
