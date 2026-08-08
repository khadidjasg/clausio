from rest_framework import serializers

from .models import SystemSettings, UserPreferences, WorkspaceSettings


class UserPreferencesSerializer(serializers.ModelSerializer):
    autoGenerateSpec = serializers.BooleanField(source="auto_generate_spec")
    autoSave = serializers.BooleanField(source="auto_save")
    defaultExportFormat = serializers.ChoiceField(
        source="default_export_format", choices=UserPreferences.ExportFormat.choices
    )
    aiOutputLanguage = serializers.ChoiceField(
        source="ai_output_language", choices=UserPreferences.AIOutputLanguage.choices
    )
    theme = serializers.ChoiceField(choices=UserPreferences.Theme.choices, required=False)
    notifications = serializers.BooleanField(required=False)

    class Meta:
        model = UserPreferences
        fields = [
            "autoGenerateSpec",
            "autoSave",
            "defaultExportFormat",
            "aiOutputLanguage",
            "theme",
            "notifications",
        ]


class WorkspaceSettingsSerializer(serializers.ModelSerializer):
    autoGenerateSpec = serializers.BooleanField(source="auto_generate_spec")
    autoSave = serializers.BooleanField(source="auto_save")
    defaultExportFormat = serializers.ChoiceField(
        source="default_export_format", choices=UserPreferences.ExportFormat.choices
    )
    aiOutputLanguage = serializers.ChoiceField(
        source="ai_output_language", choices=UserPreferences.AIOutputLanguage.choices
    )
    defaultTemplate = serializers.CharField(
        source="default_template", required=False, allow_blank=True
    )
    branding = serializers.JSONField(required=False)
    security = serializers.JSONField(required=False)
    integrations = serializers.JSONField(required=False)

    class Meta:
        model = WorkspaceSettings
        fields = [
            "autoGenerateSpec",
            "autoSave",
            "defaultExportFormat",
            "aiOutputLanguage",
            "defaultTemplate",
            "branding",
            "security",
            "integrations",
        ]


class SystemSettingsSerializer(serializers.ModelSerializer):
    maintenanceMode = serializers.BooleanField(source="maintenance_mode", read_only=True)
    version = serializers.CharField(read_only=True)
    lastUpdated = serializers.DateTimeField(source="updated_at", read_only=True)
    features = serializers.SerializerMethodField()

    class Meta:
        model = SystemSettings
        fields = ["maintenanceMode", "version", "lastUpdated", "features"]

    def get_features(self, obj) -> dict[str, bool]:
        return {
            "aiGeneration": obj.feature_ai_generation,
            "documentEditor": obj.feature_document_editor,
            "teamCollaboration": obj.feature_team_collaboration,
            "analytics": obj.feature_analytics,
        }
