from django.db import models

from apps.clients.models import Project


class Specification(models.Model):
    """Le cahier des charges genere pour un projet. Contenu stocke en JSONB (structure flexible)."""

    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name="specification")
    content = models.JSONField(
        default=dict, help_text="Sections structurees : objectifs, perimetre, delais, etc."
    )
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Cahier des charges - {self.project.title} (v{self.version})"


class SpecRevision(models.Model):
    """Historique des modifications (edition manuelle ou via l'IA)."""

    class Origin(models.TextChoices):
        AI_GENERATED = "ai_generated", "Genere par l'IA"
        AI_EDIT = "ai_edit", "Modifie via demande a l'IA"
        MANUAL_EDIT = "manual_edit", "Modifie manuellement"

    specification = models.ForeignKey(
        Specification, on_delete=models.CASCADE, related_name="revisions"
    )
    origin = models.CharField(max_length=20, choices=Origin.choices)
    instruction = models.TextField(
        blank=True, help_text="Instruction envoyee a l'IA, si applicable"
    )
    content_snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
