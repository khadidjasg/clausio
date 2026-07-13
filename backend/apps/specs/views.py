from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.services.spec_editor import apply_ai_edit

from .models import Specification
from .serializers import AskAIEditSerializer, SpecificationSerializer


class SpecificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SpecificationSerializer

    def get_queryset(self):
        return Specification.objects.filter(project__owner=self.request.user)

    @action(detail=True, methods=["post"], url_path="ask-ai")
    def ask_ai(self, request, pk=None):
        """L'utilisateur demande a l'IA de modifier une partie du cahier des charges (ex: 'plus formel')."""
        spec = self.get_object()
        serializer = AskAIEditSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = apply_ai_edit(spec, serializer.validated_data["instruction"])
        return Response(SpecificationSerializer(updated).data, status=status.HTTP_200_OK)
