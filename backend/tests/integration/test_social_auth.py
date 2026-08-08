"""
Social authentication (Google / GitHub).

Central security principle: the backend NEVER trusts what the frontend
claims (email, name...). It always verifies directly with the provider
(Google or GitHub) that the token/code is genuine, then only stores
information confirmed as verified by that provider (e.g.
email_verified=True from Google).
"""

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.crypto import get_random_string
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


def _generate_unique_username(email: str) -> str:
    base = email.split("@")[0][:25] or "user"
    username = base
    while User.objects.filter(username=username).exists():
        username = f"{base}_{get_random_string(5).lower()}"
    return username


def _tokens_for(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def _find_or_create_user(*, email: str, full_name: str, provider: str) -> tuple:
    """One email = one account, guaranteed by the unique constraint in the
    database. If the account already exists (created via email/password or
    another provider), we simply log it in instead of creating a duplicate."""
    email = email.strip().lower()
    user, created = User.objects.get_or_create(
        email__iexact=email,
        defaults={
            "email": email,
            "username": _generate_unique_username(email),
            "full_name": full_name or email.split("@")[0],
            "auth_provider": provider,
            "email_verified": True,  # verified by Google/GitHub, no need to re-verify
        },
    )
    if created:
        user.set_unusable_password()  # no local password for an OAuth-created account
        user.save(update_fields=["password"])
    elif not user.full_name.strip() and full_name:
        # Sync name from provider only if the account has no name yet.
        # Never overwrite a name the user already set via profile/onboarding.
        user.full_name = full_name
        user.save(update_fields=["full_name"])
    return user, created


class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField()

    def validate_id_token(self, value):
        if not settings.GOOGLE_OAUTH_CLIENT_ID:
            raise serializers.ValidationError(
                "GOOGLE_OAUTH_CLIENT_ID is not configured server-side."
            )
        try:
            # Real cryptographic verification against Google's servers:
            # token signature, expiration, and match against OUR client_id.
            payload = google_id_token.verify_oauth2_token(
                value, google_requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
            )
        except ValueError as exc:
            raise AuthenticationFailed(f"Invalid Google token: {exc}") from exc

        if not payload.get("email_verified", False):
            raise AuthenticationFailed("Google email not verified by Google.")

        return payload

    def save(self):
        payload = self.validated_data["id_token"]
        user, created = _find_or_create_user(
            email=payload["email"],
            full_name=payload.get("name", ""),
            provider=User.AuthProvider.GOOGLE,
        )
        return user, created


class GithubAuthSerializer(serializers.Serializer):
    code = serializers.CharField()

    def validate_code(self, value):
        if not settings.GITHUB_OAUTH_CLIENT_ID or not settings.GITHUB_OAUTH_CLIENT_SECRET:
            raise serializers.ValidationError(
                "GitHub OAuth credentials are not configured server-side."
            )

        # Step 1: exchange the authorization code for an access_token
        # DIRECTLY with GitHub (never trusted from the frontend).
        token_response = requests.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
                "client_secret": settings.GITHUB_OAUTH_CLIENT_SECRET,
                "code": value,
            },
            timeout=10,
        )
        token_data = token_response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise AuthenticationFailed(
                token_data.get("error_description", "Invalid or expired GitHub code.")
            )

        # Step 2: fetch the user profile with this access_token
        profile_response = requests.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        if profile_response.status_code != 200:
            raise AuthenticationFailed("Unable to fetch the GitHub profile.")
        profile = profile_response.json()

        # Step 3: fetch the VERIFIED email (the public profile email may be empty/fake)
        emails_response = requests.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        verified_email = None
        if emails_response.status_code == 200:
            for entry in emails_response.json():
                if entry.get("verified") and entry.get("primary"):
                    verified_email = entry["email"]
                    break
            if not verified_email:
                for entry in emails_response.json():
                    if entry.get("verified"):
                        verified_email = entry["email"]
                        break

        if not verified_email:
            raise AuthenticationFailed(
                "No verified email found on this GitHub account. "
                "The frontend must request the 'user:email' scope."
            )

        return {"email": verified_email, "full_name": profile.get("name") or profile.get("login")}

    def save(self):
        data = self.validated_data["code"]
        user, created = _find_or_create_user(
            email=data["email"],
            full_name=data["full_name"],
            provider=User.AuthProvider.GITHUB,
        )
        return user, created
