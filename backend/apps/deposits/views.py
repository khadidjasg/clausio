from rest_framework import viewsets

from core.services.pipeline import launch_processing_pipeline

from .models import Deposit
from .serializers import DepositSerializer


class DepositViewSet(viewsets.ModelViewSet):
    serializer_class = DepositSerializer

    def get_queryset(self):
        return Deposit.objects.filter(project__owner=self.request.user)

    def perform_create(self, serializer):
        deposit = serializer.save()
        launch_processing_pipeline(deposit.id)
