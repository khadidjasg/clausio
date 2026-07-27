import pytest


@pytest.mark.django_db
class TestRegister:
    def test_register_creates_user_and_hashes_password(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Amine Freelance",
                "email": "nouveau@clausio.dev",
                "password": "motdepasse123",
                "confirmPassword": "motdepasse123",
                "company": "Studio Test",
            },
        )
        assert response.status_code == 201
        assert "password" not in response.data
        assert response.data["fullName"] == "Amine Freelance"

        from django.contrib.auth import get_user_model

        user = get_user_model().objects.get(email="nouveau@clausio.dev")
        assert user.check_password("motdepasse123")
        # Le username technique est genere automatiquement, jamais fourni par le frontend
        assert user.username

    def test_register_rejects_mismatched_passwords(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "Test User",
                "email": "mismatch@clausio.dev",
                "password": "motdepasse123",
                "confirmPassword": "autrechose123",
            },
        )
        assert response.status_code == 400
        assert "confirmPassword" in response.data

    def test_register_rejects_weak_password(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "fullName": "User Faible",
                "email": "faible@clausio.dev",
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
                "fullName": "Autre Nom",
                "email": user.email,
                "password": "motdepasse123",
                "confirmPassword": "motdepasse123",
            },
        )
        assert response.status_code == 400
        assert "email" in response.data

    def test_register_rejects_missing_full_name(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "email": "sans-nom@clausio.dev",
                "password": "motdepasse123",
                "confirmPassword": "motdepasse123",
            },
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_with_valid_credentials_returns_tokens(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "motdepasse123"},
        )
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_with_wrong_password_is_rejected(self, api_client, user):
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "mauvais_mdp"},
        )
        assert response.status_code == 401

    def test_login_with_unknown_email_is_rejected(self, api_client):
        response = api_client.post(
            "/api/auth/login/",
            {"email": "inconnu@clausio.dev", "password": "peu-importe123"},
        )
        assert response.status_code == 401


@pytest.mark.django_db
class TestTokenRefresh:
    def test_refresh_with_valid_token_returns_new_access(self, api_client, user):
        login = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "motdepasse123"},
        )
        refresh_token = login.data["refresh"]

        response = api_client.post("/api/auth/refresh/", {"refresh": refresh_token})
        assert response.status_code == 200
        assert "access" in response.data

    def test_refresh_with_invalid_token_is_rejected(self, api_client):
        response = api_client.post("/api/auth/refresh/", {"refresh": "token-invalide"})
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
        response = authenticated_client.patch("/api/auth/me/", {"company": "Nouvelle Agence"})
        assert response.status_code == 200
        assert response.data["company"] == "Nouvelle Agence"
