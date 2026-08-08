from rest_framework import serializers

from apps.clients.models import Project

from .models import ActiveDraft, DraftImage
from .sanitize import sanitize_html

SECTION_TYPES = {"heading1", "heading2", "heading3", "paragraph", "list", "checklist"}
SECTION_ALIGNS = {"left", "center", "right", "justify"}


class DocumentSectionSerializer(serializers.Serializer):
    """Validates one entry of ActiveDraft.sections."""

    id = serializers.CharField(max_length=128)
    title = serializers.CharField(allow_blank=True, max_length=500)
    # Rich-text HTML, sanitized on the way in.
    content = serializers.CharField(allow_blank=True)
    type = serializers.ChoiceField(choices=sorted(SECTION_TYPES))
    align = serializers.ChoiceField(choices=sorted(SECTION_ALIGNS))

    def validate_content(self, value: str) -> str:
        return sanitize_html(value)


class ActiveDraftSerializer(serializers.ModelSerializer):
    contractId = serializers.CharField(source="contract_id", required=False, allow_blank=True)
    clientName = serializers.CharField(source="client_name", required=False, allow_blank=True)
    projectName = serializers.CharField(source="project_name", required=False, allow_blank=True)
    # Optional project tag (picked from the editor). Still one draft per user.
    projectId = serializers.PrimaryKeyRelatedField(
        source="project", queryset=Project.objects.none(), required=False, allow_null=True
    )
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
    sections = DocumentSectionSerializer(many=True, required=False)

    class Meta:
        model = ActiveDraft
        fields = [
            "contractId",
            "title",
            "clientName",
            "projectName",
            "projectId",
            "language",
            "sections",
            "source",
            "createdAt",
            "updatedAt",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Restrict projectId to the user's own projects (prevents IDOR).
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields["projectId"].queryset = Project.objects.filter(owner=request.user)

    def create(self, validated_data):
        owner = self.context["request"].user
        sections = validated_data.pop("sections", [])
        draft, _ = ActiveDraft.objects.update_or_create(
            owner=owner, defaults={**validated_data, "sections": sections}
        )
        return draft

    def update(self, instance, validated_data):
        if "sections" in validated_data:
            instance.sections = validated_data.pop("sections")
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class SectionsOnlySerializer(serializers.Serializer):
    """PUT /editor/active/sections/ body."""

    sections = DocumentSectionSerializer(many=True)


class DraftImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = DraftImage
        fields = ["id", "url", "created_at"]

    def get_url(self, obj: DraftImage) -> str:
        request = self.context.get("request")
        image_url = obj.image.url
        return request.build_absolute_uri(image_url) if request else image_url
