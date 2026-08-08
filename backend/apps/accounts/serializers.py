from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils.crypto import get_random_string
from rest_framework import serializers

User = get_user_model()


def _generate_unique_username(email: str) -> str:
    """Derives a unique username from the email. Not exposed to the client."""
    base = email.split("@")[0][:25] or "user"
    username = base
    while User.objects.filter(username=username).exists():
        username = f"{base}_{get_random_string(5).lower()}"
    return username


class UserSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", required=False, allow_blank=True)
    company = serializers.CharField(source="company_name", required=False, allow_blank=True)
    role = serializers.CharField(required=False, allow_blank=True)
    pendingEmail = serializers.EmailField(source="pending_email", read_only=True)
    # Used by the frontend to hide the password change form for OAuth accounts.
    authProvider = serializers.CharField(source="auth_provider", read_only=True)
    # Renders as an absolute URL on read (requires request in context).
    # Accepts multipart upload on write, not base64.
    avatar = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            "id",
            "fullName",
            "email",
            "pendingEmail",
            "company",
            "role",
            "avatar",
            "email_verified",
            "authProvider",
            "created_at",
        ]
        # Email changes go through the verification flow below,
        # never a direct PATCH.
        read_only_fields = ["id", "email", "created_at", "email_verified"]


class ChangePasswordSerializer(serializers.Serializer):
    """Authenticated password change. For logged-out reset,
    use the forgot-password flow."""

    currentPassword = serializers.CharField(write_only=True)
    newPassword = serializers.CharField(write_only=True)
    confirmNewPassword = serializers.CharField(write_only=True)

    def validate_currentPassword(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_newPassword(self, value):
        validate_password(value, user=self.context["request"].user)
        return value

    def validate(self, attrs):
        if attrs["newPassword"] != attrs.pop("confirmNewPassword", None):
            raise serializers.ValidationError(
                {"confirmNewPassword": "The two passwords do not match."}
            )
        return attrs


class RequestEmailChangeSerializer(serializers.Serializer):
    """Starts an email change. Does not modify `email` until verified."""

    newEmail = serializers.EmailField()

    def validate_newEmail(self, value):
        request = self.context["request"]
        user = request.user

        # OAuth accounts (Google/GitHub) have no local password
        # (set_unusable_password() at creation, see social_auth.py) --
        # signing back in ONLY works because the provider hands us back the
        # same verified email, which we look up to find the account. If
        # that email were changed, the next OAuth login would fail to match
        # any existing user and either spin up a blank duplicate account or
        # leave the person locked out entirely, with the original account
        # (and its data) orphaned and unreachable. Block it outright rather
        # than let that happen.
        if user.auth_provider != User.AuthProvider.LOCAL:
            raise serializers.ValidationError(
                f"Your account uses {user.get_auth_provider_display()} to sign in. "
                "Its email is managed by that provider and can't be changed here."
            )

        if value.lower() == user.email.lower():
            raise serializers.ValidationError("This is already your current email.")
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account already exists with this email.")
        return value


class ConfirmEmailChangeSerializer(serializers.Serializer):
    """Confirms and applies a pending email change."""

    code = serializers.CharField(max_length=6, min_length=6)


class RegisterSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    password = serializers.CharField(write_only=True, min_length=8)
    confirmPassword = serializers.CharField(write_only=True)
    company = serializers.CharField(source="company_name", required=False, allow_blank=True)
    # Not collected at signup — filled during onboarding (POST/PATCH /auth/me/).

    class Meta:
        model = User
        fields = ["fullName", "email", "password", "confirmPassword", "company"]

    def validate_password(self, value):
        # Runs Django's configured password validators.
        validate_password(value)
        return value

    def validate_email(self, value):
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account already exists with this email.")
        return value

    def validate(self, attrs):
        if attrs.get("password") != attrs.pop("confirmPassword", None):
            raise serializers.ValidationError(
                {"confirmPassword": "The two passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        validated_data["username"] = _generate_unique_username(validated_data["email"])
        return User.objects.create_user(**validated_data)


class DeleteAccountSerializer(serializers.Serializer):
    """Confirms permanent account deletion.

    Local accounts (email/password) must re-enter their current password,
    the same safeguard used by ChangePasswordSerializer, so a hijacked
    session or an idle unlocked laptop can't wipe the account in one click.
    OAuth accounts (Google/GitHub) have no local password to check, so
    `password` is simply ignored for them -- see validate() below.
    """

    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if user.auth_provider == User.AuthProvider.LOCAL:
            if not user.check_password(attrs.get("password", "")):
                raise serializers.ValidationError({"password": "Incorrect password."})
        return attrs
