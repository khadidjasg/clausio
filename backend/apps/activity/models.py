from django.conf import settings
from django.db import models


class Activity(models.Model):
    """A single entry in a user's activity feed.

    Created server-side (see services.py::log_activity) when something
    notable happens. The frontend only reads this list (GET /api/activity/),
    never writes to it.
    """

    class Source(models.TextChoices):
        # Must stay in sync with the frontend's RecentActivity['source'] type.
        AI = "AI", "AI"
        UPLOAD = "Upload", "Upload"
        MANUAL = "Manual", "Manual"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities"
    )
    title = models.CharField(max_length=255)
    description = models.CharField(max_length=500, blank=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)

    # Nullable + SET_NULL: deleting the related object must not delete history.
    project = models.ForeignKey(
        "clients.Project", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    client = models.ForeignKey(
        "clients.Client", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    specification = models.ForeignKey(
        "specs.Specification", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "activities"

    def __str__(self) -> str:
        return f"{self.title} ({self.owner})"
