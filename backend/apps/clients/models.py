from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+[1-9]\d{7,14}$",
    message="Le numero doit etre au format international E.164, ex: +213612345678",
)


class Client(models.Model):
    """Le client final du freelance (celui avec qui il echange pour un projet)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clients"
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[phone_validator],
        help_text="Format E.164 (ex: +213612345678), pour le rattachement WhatsApp",
    )
    company = models.CharField(max_length=255, blank=True)
    address = models.CharField(max_length=255, blank=True)
    website = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "phone_number"],
                condition=~models.Q(phone_number=""),
                name="unique_phone_per_owner",
            )
        ]

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    """Un projet = un cahier des charges a produire pour un client donne."""

    class Status(models.TextChoices):
        # Valeurs identiques au type ProjectStatus du frontend (types/index.ts)
        DRAFT = "Draft", "Draft"
        PROCESSING = "Processing", "Processing"
        COMPLETED = "Completed", "Completed"

    class Source(models.TextChoices):
        # Valeurs identiques au type ProjectSource du frontend (types/index.ts)
        WHATSAPP = "WhatsApp", "WhatsApp"
        MEETING_AUDIO = "Meeting Audio", "Meeting Audio"
        VIDEO = "Video", "Video"
        MANUAL = "Manual", "Manual"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects"
    )
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="projects")
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.MANUAL)
    progress = models.PositiveSmallIntegerField(default=0)
    description = models.TextField(blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.client.name})"
