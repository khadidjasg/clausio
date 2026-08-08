from rest_framework import serializers

from .models import Specification, SpecRevision


class SpecificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specification
        fields = ["id", "project", "content", "version", "updated_at", "created_at"]
        read_only_fields = ["id", "version", "updated_at", "created_at"]


class AskAIEditSerializer(serializers.Serializer):
    instruction = serializers.CharField(help_text="E.g.: make the timeline section more formal")


class SpecRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecRevision
        fields = ["id", "origin", "instruction", "content_snapshot", "created_at"]
