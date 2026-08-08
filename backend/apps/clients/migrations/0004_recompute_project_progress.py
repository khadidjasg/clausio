from django.db import migrations

# Same mapping as Project.PROGRESS_BY_STATUS (apps/clients/models.py).
# Duplicated here on purpose: migrations must not import app code, since the
# mapping in models.py is free to change later while this historical
# migration should keep doing exactly what it did when it ran.
PROGRESS_BY_STATUS = {
    "Draft": 25,
    "Processing": 70,
    "Completed": 100,
}


def recompute_progress(apps, schema_editor):
    Project = apps.get_model("clients", "Project")
    for status_value, progress_value in PROGRESS_BY_STATUS.items():
        Project.objects.filter(status=status_value).exclude(progress=progress_value).update(
            progress=progress_value
        )


def noop_reverse(apps, schema_editor):
    # Nothing to revert to: the previous progress values weren't meaningful
    # (they were free-form, manually-set numbers before this migration).
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0003_alter_client_phone_number_and_more"),
    ]

    operations = [
        migrations.RunPython(recompute_progress, noop_reverse),
    ]
