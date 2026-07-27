from rest_framework import serializers

from .models import Client, Project


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ["id", "name", "email", "phone_number", "created_at"]
        read_only_fields = ["id", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "client", "title", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sécurité : un utilisateur ne doit pouvoir rattacher un projet
        # qu'à l'un de ses propres clients (sinon IDOR via l'id du client).
        request = self.context.get("request")
        if request is not None:
            self.fields["client"].queryset = Client.objects.filter(owner=request.user)
