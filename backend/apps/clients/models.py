from django.conf import settings
from django.db import models


class Client(models.Model):
    """Le client final du freelance (celui avec qui il echange pour un projet)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clients"
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(
        max_length=32, blank=True, help_text="Pour le rattachement WhatsApp"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    """Un projet = un cahier des charges a produire pour un client donne."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        PROCESSING = "processing", "En traitement"
        READY = "ready", "Pret"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects"
    )
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.client.name})"
