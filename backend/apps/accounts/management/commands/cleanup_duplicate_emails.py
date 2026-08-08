"""
Removes duplicate accounts (same email, different case) that block
migration 0010_user_unique_email_ci (case-insensitive unique constraint
on User.email).

Usage:
    docker compose exec backend python manage.py cleanup_duplicate_emails
        -> prints a report only (no changes), to preview what would happen.

    docker compose exec backend python manage.py cleanup_duplicate_emails --apply
        -> actually deletes "empty" duplicates (no related data: no client,
           project, etc.), always keeping the oldest account (lowest id)
           for each email. Duplicates that HAVE related data are never
           deleted automatically — they are only listed, for manual
           decision (merge them by hand, or choose which one to keep).
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Count
from django.db.models.functions import Lower

User = get_user_model()


class Command(BaseCommand):
    help = "Detects/removes duplicate User accounts (same email, different case)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Actually delete duplicates with no related data (default: report only).",
        )

    def _related_counts(self, user) -> dict:
        """Returns a mapping of reverse relation accessor names to the
        number of related objects pointing to this user."""
        counts = {}
        for rel in user._meta.related_objects:
            accessor = rel.get_accessor_name()
            if not accessor:
                continue
            try:
                manager = getattr(user, accessor)
                count = manager.all().count() if hasattr(manager, "all") else None
            except Exception:
                count = None
            if count:
                counts[accessor] = count
        return counts

    def handle(self, *args, **options):
        apply_changes = options["apply"]

        duplicated_emails = (
            User.objects.exclude(email="")
            .annotate(email_lower=Lower("email"))
            .values("email_lower")
            .annotate(n=Count("id"))
            .filter(n__gt=1)
            .values_list("email_lower", flat=True)
        )

        duplicated_emails = list(duplicated_emails)
        if not duplicated_emails:
            self.stdout.write(
                self.style.SUCCESS("No duplicate emails found. You can run the migration.")
            )
            return

        self.stdout.write(f"{len(duplicated_emails)} duplicate email(s) found:\n")

        for email_lower in duplicated_emails:
            users = list(User.objects.filter(email__iexact=email_lower).order_by("id"))
            keep, *dupes = users
            self.stdout.write(f"\n=== {email_lower} ({len(users)} accounts) ===")
            self.stdout.write(
                f"  KEEP: id={keep.id} username={keep.username!r} email={keep.email!r} "
                f"provider={keep.auth_provider} created={keep.created_at}"
            )
            for dupe in dupes:
                related = self._related_counts(dupe)
                if related:
                    self.stdout.write(
                        self.style.WARNING(
                            f"  SKIPPED (merge manually): id={dupe.id} "
                            f"username={dupe.username!r} email={dupe.email!r} -- "
                            f"has related data: {related}"
                        )
                    )
                    continue

                action = "DELETED" if apply_changes else "WOULD DELETE (dry-run)"
                self.stdout.write(
                    f"  {action}: id={dupe.id} username={dupe.username!r} (no related data)"
                )
                if apply_changes:
                    dupe.delete()

        if not apply_changes:
            self.stdout.write(
                self.style.NOTICE(
                    "\nNo changes made (dry-run). Re-run with --apply to actually delete "
                    "duplicates with no related data."
                )
            )
