from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils.crypto import get_random_string
from rest_framework import serializers

User = get_user_model()


def _generate_unique_username(email: str) -> str:
    """Le frontend n'envoie pas de username : on le dérive de l'email
    et on garantit son unicité côté serveur (jamais exposé au client)."""
    base = email.split("@")[0][:25] or "user"
    username = base
    while User.objects.filter(username=username).exists():
        username = f"{base}_{get_random_string(5).lower()}"
    return username


class UserSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name", required=False, allow_blank=True)
    company = serializers.CharField(source="company_name", required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["id", "fullName", "email", "company", "email_verified", "created_at"]
        read_only_fields = ["id", "created_at", "email_verified"]


class RegisterSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    password = serializers.CharField(write_only=True, min_length=8)
    confirmPassword = serializers.CharField(write_only=True)
    company = serializers.CharField(source="company_name", required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["fullName", "email", "password", "confirmPassword", "company"]

    def validate_password(self, value):
        # Applique les validateurs configures dans AUTH_PASSWORD_VALIDATORS
        # (longueur, mots de passe communs, similarite avec l'utilisateur, etc.)
        validate_password(value)
        return value

    def validate_email(self, value):
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Un compte existe déjà avec cet email.")
        return value

    def validate(self, attrs):
        if attrs.get("password") != attrs.pop("confirmPassword", None):
            raise serializers.ValidationError(
                {"confirmPassword": "Les deux mots de passe ne correspondent pas."}
            )
        return attrs

    def create(self, validated_data):
        validated_data["username"] = _generate_unique_username(validated_data["email"])
        return User.objects.create_user(**validated_data)
