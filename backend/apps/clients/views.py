from rest_framework import filters, viewsets

from .models import Client, Project
from .serializers import ClientSerializer, ProjectSerializer


class ClientViewSet(viewsets.ModelViewSet):
    serializer_class = ClientSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # ?search=acme -> cherche dans le nom, l'email, l'entreprise et le telephone
    search_fields = ["name", "email", "company", "phone_number"]
    # ?ordering=name ou ?ordering=-created_at (le - inverse le tri)
    ordering_fields = ["name", "created_at", "updated_at"]

    def get_queryset(self):
        return Client.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # ?search=refonte -> cherche dans le nom et la description du projet
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "updated_at", "deadline", "progress"]

    def get_queryset(self):
        queryset = Project.objects.filter(owner=self.request.user)

        # Filtres exacts, combinables : ?status=Draft&source=Manual&clientId=3
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        source_param = self.request.query_params.get("source")
        if source_param:
            queryset = queryset.filter(source=source_param)

        client_id = self.request.query_params.get("clientId")
        if client_id:
            queryset = queryset.filter(client_id=client_id)

        return queryset

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
