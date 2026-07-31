import os

from django.conf import settings
from rest_framework import serializers

from apps.clients.models import Project

from .models import Deposit

# Types de fichiers acceptes et tailles maximales par categorie.
# Choix assume : limites genereuses pour des enregistrements de reunion
# reels (jusqu'a ~1h de video), sans autoriser n'importe quoi.
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}
MAX_AUDIO_SIZE = 100 * 1024 * 1024  # 100 Mo
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500 Mo


class DepositSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deposit
        fields = [
            "id",
            "project",
            "source_type",
            "status",
            "file",
            "raw_text",
            "transcript",
            "created_at",
        ]
        read_only_fields = ["id", "status", "transcript", "created_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Securite : un utilisateur ne peut deposer un fichier que sur l'un
        # de ses propres projets (sinon IDOR via l'id du projet, comme pour
        # Project.client corrige precedemment).
        request = self.context.get("request")
        if request is not None:
            self.fields["project"].queryset = Project.objects.filter(owner=request.user)
        # Cet endpoint gere le depot manuel de fichiers (jour 4). Les depots
        # WhatsApp (export .zip et webhook live) arrivent par d'autres
        # entrees (jour 5+), pas par cette creation directe.
        self.fields["source_type"].choices = [
            (Deposit.SourceType.AUDIO, Deposit.SourceType.AUDIO.label),
            (Deposit.SourceType.VIDEO, Deposit.SourceType.VIDEO.label),
        ]

    def validate(self, attrs):
        source_type = attrs.get("source_type")
        file = attrs.get("file")

        if source_type in (Deposit.SourceType.AUDIO, Deposit.SourceType.VIDEO):
            if not file:
                raise serializers.ValidationError(
                    {"file": "Un fichier est obligatoire pour un depot audio ou video."}
                )

            extension = os.path.splitext(file.name)[1].lower()
            allowed = (
                ALLOWED_AUDIO_EXTENSIONS
                if source_type == Deposit.SourceType.AUDIO
                else ALLOWED_VIDEO_EXTENSIONS
            )
            if extension not in allowed:
                raise serializers.ValidationError(
                    {
                        "file": (
                            f"Extension '{extension}' non supportee pour un depot "
                            f"{source_type}. Formats acceptes : {', '.join(sorted(allowed))}"
                        )
                    }
                )

            max_size = (
                MAX_AUDIO_SIZE if source_type == Deposit.SourceType.AUDIO else MAX_VIDEO_SIZE
            )
            if file.size > max_size:
                raise serializers.ValidationError(
                    {
                        "file": (
                            f"Fichier trop volumineux ({file.size / 1024 / 1024:.1f} Mo). "
                            f"Maximum : {max_size / 1024 / 1024:.0f} Mo."
                        )
                    }
                )

        return attrs
