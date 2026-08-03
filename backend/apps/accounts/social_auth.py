"""
Authentification sociale (Google / GitHub).

Principe de securite central : le backend ne fait JAMAIS confiance a ce que
le frontend affirme (email, nom...). Il revient toujours verifier directement
aupres du fournisseur (Google ou GitHub) que le jeton/code est authentique,
puis ne recupere QUE les informations confirmees comme verifiees par ce
fournisseur (ex : email_verified=True chez Google).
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
    """Un email = un seul compte, garanti par la contrainte unique en base.
    Si le compte existe deja (cree via email/mdp ou un autre provider), on
    se contente de le connecter plutot que de creer un doublon."""
    email = email.strip().lower()
    user, created = User.objects.get_or_create(
        email__iexact=email,
        defaults={
            "email": email,
            "username": _generate_unique_username(email),
            "full_name": full_name or email.split("@")[0],
            "auth_provider": provider,
            "email_verified": True,  # verifie par Google/GitHub, pas besoin de re-verifier
        },
    )
    if created:
        user.set_unusable_password()  # pas de mot de passe local pour un compte cree via OAuth
        user.save(update_fields=["password"])
    return user, created


class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField()

    def validate_id_token(self, value):
        if not settings.GOOGLE_OAUTH_CLIENT_ID:
            raise serializers.ValidationError(
                "GOOGLE_OAUTH_CLIENT_ID n'est pas configure cote serveur."
            )
        try:
            # Verification cryptographique reelle aupres des serveurs Google :
            # signature du jeton, expiration, et correspondance avec NOTRE client_id.
            payload = google_id_token.verify_oauth2_token(
                value, google_requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
            )
        except ValueError as exc:
            raise AuthenticationFailed(f"Jeton Google invalide : {exc}") from exc

        if not payload.get("email_verified", False):
            raise AuthenticationFailed("Email Google non verifie par Google.")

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
                "Identifiants GitHub OAuth non configures cote serveur."
            )

        # Etape 1 : echanger le code d'autorisation contre un access_token
        # DIRECTEMENT aupres de GitHub (jamais confie par le frontend).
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
                token_data.get("error_description", "Code GitHub invalide ou expire.")
            )

        # Etape 2 : recuperer le profil utilisateur avec ce access_token
        profile_response = requests.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        if profile_response.status_code != 200:
            raise AuthenticationFailed("Impossible de recuperer le profil GitHub.")
        profile = profile_response.json()

        # Etape 3 : recuperer l'email VERIFIE (l'email public du profil peut etre vide/faux)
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
                "Aucun email verifie trouve sur ce compte GitHub. "
                "Le frontend doit demander le scope 'user:email'."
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
