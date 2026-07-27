from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Utilisateur = freelance ou membre d'une agence utilisant Clausio."""

    class AuthProvider(models.TextChoices):
        LOCAL = "local", "Email/mot de passe"
        GOOGLE = "google", "Google"
        GITHUB = "github", "GitHub"

    full_name = models.CharField(max_length=255, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    auth_provider = models.CharField(
        max_length=20, choices=AuthProvider.choices, default=AuthProvider.LOCAL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.email or self.username
