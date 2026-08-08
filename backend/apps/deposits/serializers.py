import os

from rest_framework import serializers

from apps.clients.models import Project

from .models import Deposit

# Generous limits for real meeting recordings without allowing arbitrary files.
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}
MAX_AUDIO_SIZE = 100 * 1024 * 1024  # 100 MB
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500 MB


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
        # Restrict project to the user's own projects (prevents IDOR).
        request = self.context.get("request")
        if request is not None and request.user.is_authenticated:
            self.fields["project"].queryset = Project.objects.filter(owner=request.user)
        # Manual file deposits only. WhatsApp deposits use separate endpoints.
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
                    {"file": "A file is required for an audio or video deposit."}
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
                            f"Extension '{extension}' is not supported for a "
                            f"{source_type} deposit. Accepted formats: {', '.join(sorted(allowed))}"
                        )
                    }
                )

            max_size = MAX_AUDIO_SIZE if source_type == Deposit.SourceType.AUDIO else MAX_VIDEO_SIZE
            if file.size > max_size:
                raise serializers.ValidationError(
                    {
                        "file": (
                            f"File too large ({file.size / 1024 / 1024:.1f} MB). "
                            f"Maximum: {max_size / 1024 / 1024:.0f} MB."
                        )
                    }
                )

        return attrs
