from django.db import models

from apps.clients.models import Project


class Specification(models.Model):
    """The spec document generated for a project. Content stored as JSONB (flexible structure)."""

    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name="specification")
    content = models.JSONField(
        default=dict, help_text="Structured sections: objectives, scope, timeline, etc."
    )
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Spec document - {self.project.name} (v{self.version})"


class SpecRevision(models.Model):
    """History of edits (manual or via AI)."""

    class Origin(models.TextChoices):
        AI_GENERATED = "ai_generated", "AI generated"
        AI_EDIT = "ai_edit", "Edited via AI request"
        MANUAL_EDIT = "manual_edit", "Manually edited"

    specification = models.ForeignKey(
        Specification, on_delete=models.CASCADE, related_name="revisions"
    )
    origin = models.CharField(max_length=20, choices=Origin.choices)
    instruction = models.TextField(
        blank=True, help_text="Instruction sent to the AI, if applicable"
    )
    content_snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
