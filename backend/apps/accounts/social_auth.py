"""
Social authentication (Google / GitHub).

Central security principle: the backend NEVER trusts what the frontend
claims (email, name...). It always verifies directly with the provider
(Google or GitHub) that the token/code is genuine, then only stores
information confirmed as verified by that provider (e.g.
email_verified=True from Google).
"""

import logging

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.crypto import get_random_string
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

logger = logging.getLogger(__name__)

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
    """One email = one account, enforced by a case-insensitive unique
    constraint on User.email (accounts/migrations/0010_user_unique_email_ci.py).

    If an account already exists for this email:
      - created with the SAME provider -> this is just a repeat login,
        log it in as usual.
      - created with a DIFFERENT provider (local password, or the other
        OAuth provider) -> refuse instead of silently logging into it.
        Silently auto-linking a brand new OAuth attempt to an existing
        account the person didn't necessarily intend to reuse is a
        confusing (and, for local-password accounts, weaker-security)
        default. The person is told plainly which sign-in method already
        owns that email so they can use it instead.
    """
    email = email.strip().lower()

    # Defensive lookup: filter().first() avoids MultipleObjectsReturned
    # if duplicate-case emails still exist (pre-migration or edge case).
    # Falls back to the oldest account (lowest id) rather than crashing.
    existing = User.objects.filter(email__iexact=email).order_by("id").first()
    if existing is not None:
        if existing.auth_provider != provider:
            raise AuthenticationFailed(
                {
                    "detail": (
                        f"An account already exists with this email, signed in with "
                        f"{existing.get_auth_provider_display()}. Please use that method "
                        "to sign in instead."
                    ),
                    "code": "email_already_registered",
                    "existingProvider": existing.auth_provider,
                }
            )
        return existing, False

    user = User.objects.create(
        email=email,
        username=_generate_unique_username(email),
        full_name=full_name or email.split("@")[0],
        auth_provider=provider,
        email_verified=True,  # verified by Google/GitHub, no need to re-verify
    )
    user.set_unusable_password()  # no local password for an OAuth-created account
    user.save(update_fields=["password"])
    return user, True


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

        # Wraps GitHub HTTP calls and JSON parsing in try/except to convert
        # network errors and malformed responses into clear 401s instead of
        # unhandled 500s.
        try:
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
        except requests.RequestException as exc:
            # Never leak the raw exception (connection internals, host/port,
            # stack trace fragments...) to the client -- it's not
            # actionable for the user and looks unprofessional. Log the
            # real cause server-side (this is almost always a network
            # reachability issue between the backend container and
            # github.com, e.g. no outbound internet / DNS / firewall --
            # not something the user can fix) and show a clean, generic
            # message instead.
            logger.warning("GitHub OAuth: could not exchange the authorization code", exc_info=exc)
            raise AuthenticationFailed(
                "Could not reach GitHub right now. Please try again in a moment."
            ) from exc
        except ValueError as exc:
            raise AuthenticationFailed(
                "GitHub returned an unexpected (non-JSON) response while "
                "exchanging the authorization code."
            ) from exc

        access_token = token_data.get("access_token")
        if not access_token:
            raise AuthenticationFailed(
                token_data.get("error_description", "Invalid or expired GitHub code.")
            )

        try:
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
                emails_payload = emails_response.json()
                for entry in emails_payload:
                    if entry.get("verified") and entry.get("primary"):
                        verified_email = entry["email"]
                        break
                if not verified_email:
                    for entry in emails_payload:
                        if entry.get("verified"):
                            verified_email = entry["email"]
                            break
        except requests.RequestException as exc:
            logger.warning("GitHub OAuth: could not fetch the profile/email", exc_info=exc)
            raise AuthenticationFailed(
                "Could not reach GitHub right now. Please try again in a moment."
            ) from exc
        except ValueError as exc:
            raise AuthenticationFailed(
                "GitHub returned an unexpected (non-JSON) response while "
                "fetching the profile/email."
            ) from exc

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
