from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """User = freelancer or agency member using Clausio."""

    class AuthProvider(models.TextChoices):
        LOCAL = "local", "Email/password"
        GOOGLE = "google", "Google"
        GITHUB = "github", "GitHub"

    full_name = models.CharField(max_length=255, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    avatar = models.FileField(upload_to="avatars/%Y/%m/", blank=True, null=True)
    role = models.CharField(
        max_length=100,
        blank=True,
        help_text="Freelancer, Agency, Project Manager, etc. Collected during onboarding.",
    )
    auth_provider = models.CharField(
        max_length=20, choices=AuthProvider.choices, default=AuthProvider.LOCAL
    )
    email_verified = models.BooleanField(default=False)
    email_verification_code = models.CharField(max_length=6, blank=True, null=True)
    email_verification_code_expires_at = models.DateTimeField(null=True, blank=True)
    password_reset_code = models.CharField(max_length=6, blank=True, null=True)
    password_reset_code_expires_at = models.DateTimeField(null=True, blank=True)
    # Email change flow: the new address is NOT applied to `email` until the
    # user confirms it with the code sent there. This keeps `email` (used to
    # log in) stable and guaranteed-owned-by-the-user at all times.
    pending_email = models.EmailField(blank=True, null=True)
    pending_email_code = models.CharField(max_length=6, blank=True, null=True)
    pending_email_code_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Enforces one email = one account (case-insensitive).
        # social_auth._find_or_create_user relies on this guarantee.
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_email_ci"),
        ]

    def __str__(self) -> str:
        return self.email or self.username
