from django.utils.timesince import timesince
from rest_framework import serializers

from .models import Activity


class ActivitySerializer(serializers.ModelSerializer):
    """Serializes Activity entries for the dashboard feed."""

    date = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()
    user = serializers.SerializerMethodField()
    projectId = serializers.PrimaryKeyRelatedField(source="project", read_only=True)
    clientId = serializers.PrimaryKeyRelatedField(source="client", read_only=True)
    contractId = serializers.PrimaryKeyRelatedField(source="specification", read_only=True)

    class Meta:
        model = Activity
        fields = [
            "id",
            "title",
            "description",
            "date",
            "time",
            "user",
            "source",
            "projectId",
            "clientId",
            "contractId",
        ]
        read_only_fields = fields

    def get_date(self, obj) -> str:
        return obj.created_at.date().isoformat()

    def get_time(self, obj) -> str:
        return f"{timesince(obj.created_at)} ago"

    def get_user(self, obj) -> str:
        return obj.owner.full_name or obj.owner.email
