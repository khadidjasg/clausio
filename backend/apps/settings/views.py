import json

from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SystemSettings, UserPreferences, WorkspaceSettings
from .serializers import (
    SystemSettingsSerializer,
    UserPreferencesSerializer,
    WorkspaceSettingsSerializer,
)

SettingsBundleSerializer = inline_serializer(
    "SettingsBundle",
    {
        "preferences": UserPreferencesSerializer(),
        "workspaceSettings": WorkspaceSettingsSerializer(),
    },
)


@extend_schema_view(
    get=extend_schema(summary="Get user preferences"),
    put=extend_schema(summary="Replace user preferences"),
    patch=extend_schema(summary="Partially update user preferences"),
)
@extend_schema(tags=["Settings"])
class PreferencesView(generics.RetrieveUpdateAPIView):
    """User preferences (auto-created on first access)."""

    serializer_class = UserPreferencesSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        obj, _ = UserPreferences.objects.get_or_create(user=self.request.user)
        return obj


@extend_schema_view(
    get=extend_schema(summary="Get workspace settings"),
    put=extend_schema(summary="Replace workspace settings"),
    patch=extend_schema(summary="Partially update workspace settings"),
)
@extend_schema(tags=["Settings"])
class WorkspaceSettingsView(generics.RetrieveUpdateAPIView):
    """User workspace configuration."""

    serializer_class = WorkspaceSettingsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        obj, _ = WorkspaceSettings.objects.get_or_create(user=self.request.user)
        return obj


@extend_schema(
    tags=["Settings"],
    summary="Get system-wide settings",
    description=(
        "App-wide settings (maintenance mode, version, feature flags). "
        "Read-only via the API; managed through the Django admin."
    ),
)
class SystemSettingsView(generics.RetrieveAPIView):
    """App-wide settings. Read-only via API, managed in admin."""

    serializer_class = SystemSettingsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return SystemSettings.current()


@extend_schema(
    tags=["Settings"],
    summary="Reset settings to defaults",
    description=(
        "Deletes and recreates the user's preferences and workspace settings "
        "with default values."
    ),
    request=None,
    responses={200: SettingsBundleSerializer},
)
class ResetSettingsView(APIView):
    """Resets user preferences and workspace settings to defaults."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SettingsBundleSerializer

    def post(self, request):
        UserPreferences.objects.filter(user=request.user).delete()
        WorkspaceSettings.objects.filter(user=request.user).delete()
        preferences = UserPreferences.objects.create(user=request.user)
        workspace = WorkspaceSettings.objects.create(user=request.user)
        return Response(
            {
                "preferences": UserPreferencesSerializer(preferences).data,
                "workspaceSettings": WorkspaceSettingsSerializer(workspace).data,
            }
        )


@extend_schema(
    tags=["Settings"],
    summary="Import settings",
    description=(
        "Restores preferences and/or workspace settings from a previously "
        "exported JSON blob (partial update — only the provided keys are applied)."
    ),
    request=inline_serializer(
        "ImportSettingsRequest",
        {
            "data": serializers.CharField(
                help_text=(
                    "JSON string (or object) with optional `preferences` "
                    "and `workspaceSettings` keys."
                )
            )
        },
    ),
    responses={
        200: SettingsBundleSerializer,
        400: OpenApiResponse(
            description="Missing `data`, invalid JSON, or a validation error in the nested payload."
        ),
    },
)
class ImportSettingsView(APIView):
    """Imports a previously exported settings JSON blob."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SettingsBundleSerializer

    def post(self, request):
        raw = request.data.get("data")
        if raw is None:
            return Response({"data": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = json.loads(raw) if isinstance(raw, str) else raw
        except (TypeError, ValueError):
            return Response(
                {"data": "Must be a valid JSON string."}, status=status.HTTP_400_BAD_REQUEST
            )

        preferences, _ = UserPreferences.objects.get_or_create(user=request.user)
        workspace, _ = WorkspaceSettings.objects.get_or_create(user=request.user)

        pref_data = payload.get("preferences")
        if pref_data:
            pref_serializer = UserPreferencesSerializer(preferences, data=pref_data, partial=True)
            pref_serializer.is_valid(raise_exception=True)
            preferences = pref_serializer.save()

        workspace_data = payload.get("workspaceSettings")
        if workspace_data:
            workspace_serializer = WorkspaceSettingsSerializer(
                workspace, data=workspace_data, partial=True
            )
            workspace_serializer.is_valid(raise_exception=True)
            workspace = workspace_serializer.save()

        return Response(
            {
                "preferences": UserPreferencesSerializer(preferences).data,
                "workspaceSettings": WorkspaceSettingsSerializer(workspace).data,
            }
        )
