from rest_framework import serializers

from .models import Deposit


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
