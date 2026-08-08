from django.urls import path

from .views import (
    ImportSettingsView,
    PreferencesView,
    ResetSettingsView,
    SystemSettingsView,
    WorkspaceSettingsView,
)

urlpatterns = [
    path("preferences/", PreferencesView.as_view(), name="settings_preferences"),
    path("workspace/", WorkspaceSettingsView.as_view(), name="settings_workspace"),
    path("system/", SystemSettingsView.as_view(), name="settings_system"),
    path("reset/", ResetSettingsView.as_view(), name="settings_reset"),
    path("import/", ImportSettingsView.as_view(), name="settings_import"),
]
