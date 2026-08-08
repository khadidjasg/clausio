from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

phone_validator = RegexValidator(
    regex=r"^\+[1-9]\d{7,14}$",
    message="The number must be in international E.164 format, e.g. +213612345678",
)


class Client(models.Model):
    """The freelancer's end client (the person they exchange with for a project)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clients"
    )
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[phone_validator],
        help_text="E.164 format (e.g. +213612345678), used to match WhatsApp messages",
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
    """A project = a spec document to be produced for a given client."""

    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        PROCESSING = "Processing", "Processing"
        COMPLETED = "Completed", "Completed"

    class Source(models.TextChoices):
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
    # Derived from status on every save. Kept as a column for query filtering.
    progress = models.PositiveSmallIntegerField(default=0)
    description = models.TextField(blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    # Maps each status to its progress percentage. Draft is intentionally
    # NOT 0%: creating a project (client assigned, name, source set) is
    # already real progress -- 0% would look identical to "nothing done
    # yet" and undersell every fresh project. Kept in sync with
    # apps/clients/migrations/0004_recompute_project_progress.py, which
    # must NOT be edited to match (historical migrations stay frozen) --
    # if this mapping changes again, add a new data migration instead.
    PROGRESS_BY_STATUS = {
        Status.DRAFT: 25,
        Status.PROCESSING: 70,
        Status.COMPLETED: 100,
    }

    def save(self, *args, **kwargs):
        self.progress = self.PROGRESS_BY_STATUS.get(self.status, self.progress)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.client.name})"
