from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.services.spec_editor import apply_ai_edit

from .models import Specification
from .serializers import AskAIEditSerializer, SpecificationSerializer


@extend_schema_view(
    list=extend_schema(summary="List specification documents"),
    retrieve=extend_schema(summary="Retrieve a specification document"),
)
@extend_schema(tags=["Specifications"])
class SpecificationViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only access to generated specification documents, plus an
    AI-assisted editing action. Specifications are produced by the
    processing pipeline and cannot be created or deleted directly via the API."""

    serializer_class = SpecificationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Specification.objects.none()
        return Specification.objects.filter(project__owner=self.request.user)

    @extend_schema(
        tags=["Specifications"],
        summary="Ask the AI to edit the specification",
        description=(
            "Applies a natural-language instruction (e.g. 'make the timeline "
            "section more formal') to the document content via the AI editing "
            "service, and returns the updated specification."
        ),
        request=AskAIEditSerializer,
        responses={
            200: SpecificationSerializer,
            400: OpenApiResponse(description="Missing or invalid `instruction`."),
        },
    )
    @action(detail=True, methods=["post"], url_path="ask-ai")
    def ask_ai(self, request, pk=None):
        """The user asks the AI to modify part of the spec document."""
        spec = self.get_object()
        serializer = AskAIEditSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = apply_ai_edit(spec, serializer.validated_data["instruction"])
        return Response(SpecificationSerializer(updated).data, status=status.HTTP_200_OK)
