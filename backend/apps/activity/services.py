"""
Records an entry in the user's activity feed.
Each call site controls the title/description directly.

Usage:
    from apps.activity.services import log_activity

    log_activity(
        owner=request.user,
        title="Client added",
        description=f"{client.name} · {client.company}",
        source="Manual",
        client=client,
    )
"""

from .models import Activity

# Hard cap per user. Activity is an append-only log — without a limit
# the table grows unbounded with no value for ancient history.
MAX_ACTIVITIES_PER_USER = 15


def log_activity(
    *,
    owner,
    title: str,
    description: str = "",
    source: str = Activity.Source.MANUAL,
    project=None,
    client=None,
    specification=None,
) -> Activity:
    entry = Activity.objects.create(
        owner=owner,
        title=title,
        description=description,
        source=source,
        project=project,
        client=client,
        specification=specification,
    )
    _trim_old_activities(owner)
    return entry


def _trim_old_activities(owner) -> None:
    """Deletes the oldest entries beyond MAX_ACTIVITIES_PER_USER."""
    stale_ids = list(
        Activity.objects.filter(owner=owner)
        .order_by("-created_at")
        .values_list("id", flat=True)[MAX_ACTIVITIES_PER_USER:]
    )
    if stale_ids:
        Activity.objects.filter(id__in=stale_ids).delete()
