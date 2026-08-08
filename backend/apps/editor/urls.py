from django.urls import path

from .views import (
    ActiveDraftImageUploadView,
    ActiveDraftSectionDetailView,
    ActiveDraftSectionsView,
    ActiveDraftView,
)

urlpatterns = [
    path("active/", ActiveDraftView.as_view(), name="active-draft"),
    path("active/sections/", ActiveDraftSectionsView.as_view(), name="active-draft-sections"),
    path(
        "active/sections/<str:section_id>/",
        ActiveDraftSectionDetailView.as_view(),
        name="active-draft-section-detail",
    ),
    path(
        "active/upload-image/",
        ActiveDraftImageUploadView.as_view(),
        name="active-draft-upload-image",
    ),
    # NOTE: POST /editor/generate/ (real AI generation, editorApi.generateContractWithAi)
    # is intentionally left unrouted -- that's the AI-generator
]
