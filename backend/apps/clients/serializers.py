import hashlib

from django.utils.timesince import timesince
from rest_framework import serializers

from .models import Client, Project

# Deterministic color per client. No DB storage needed.
_AVATAR_PALETTE = [
    "#F87171",
    "#FB923C",
    "#FBBF24",
    "#A3E635",
    "#34D399",
    "#22D3EE",
    "#60A5FA",
    "#818CF8",
    "#C084FC",
    "#F472B6",
]


def _color_for(seed: str) -> str:
    index = int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(_AVATAR_PALETTE)
    return _AVATAR_PALETTE[index]


def _initials_for(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


class ClientSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(source="phone_number", required=False, allow_blank=True)
    initials = serializers.SerializerMethodField()
    avatarColor = serializers.SerializerMethodField()
    projectsCount = serializers.SerializerMethodField()
    projectIds = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = Client
        fields = [
            "id",
            "name",
            "initials",
            "avatarColor",
            "company",
            "email",
            "phone",
            "projectsCount",
            "projectIds",
            "address",
            "website",
            "notes",
            "createdAt",
            "updatedAt",
        ]
        read_only_fields = ["id"]

    def get_initials(self, obj) -> str:
        return _initials_for(obj.name)

    def get_avatarColor(self, obj) -> str:
        return _color_for(str(obj.id) or obj.name)

    def get_projectsCount(self, obj) -> int:
        return obj.projects.count()

    def get_projectIds(self, obj) -> list[int]:
        return list(obj.projects.values_list("id", flat=True))

    def validate(self, attrs):
        phone = attrs.get("phone_number")
        request = self.context.get("request")
        if phone and request is not None:
            qs = Client.objects.filter(owner=request.user, phone_number=phone)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"phone": "Another one of your clients already uses this number."}
                )
        return attrs

    def validate_phone(self, value):
        if not value:
            return value
        cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        from django.core.exceptions import ValidationError as DjangoValidationError

        from .models import phone_validator

        try:
            phone_validator(cleaned)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0]) from exc
        return cleaned


class ProjectSerializer(serializers.ModelSerializer):
    clientId = serializers.PrimaryKeyRelatedField(source="client", queryset=Client.objects.none())
    clientName = serializers.CharField(source="client.name", read_only=True)
    clientColor = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
    updatedAgo = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "clientId",
            "clientName",
            "clientColor",
            "status",
            "progress",
            "source",
            "updatedAgo",
            "createdAt",
            "updatedAt",
            "description",
            "budget",
            "deadline",
            "tags",
        ]
        # Derived from status in Project.save(). Never client-writable.
        read_only_fields = ["id", "status", "progress"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Restrict clientId to the user's own clients (prevents IDOR).
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields["clientId"].queryset = Client.objects.filter(owner=request.user)

    def get_clientColor(self, obj) -> str:
        return _color_for(str(obj.client_id) or obj.client.name)

    def get_updatedAgo(self, obj) -> str:
        return f"{timesince(obj.updated_at)} ago"

    def validate_budget(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Budget cannot be negative.")
        return value

    def validate_deadline(self, value):
        from django.utils import timezone

        if value is not None and value < timezone.now().date():
            raise serializers.ValidationError("Deadline cannot be in the past.")
        return value
