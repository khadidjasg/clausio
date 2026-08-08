from django.db import migrations

# Same mapping as Project.PROGRESS_BY_STATUS (apps/clients/models.py) at the
# time this migration was written. Duplicated on purpose, same reasoning as
# 0004_recompute_project_progress.py: migrations must not import app code.
#
# Context: models.py's PROGRESS_BY_STATUS was at some point changed to map
# Draft -> 0%, diverging from the 25% this app was designed around (see
# 0004's own mapping/comment). Every project created or re-saved while that
# regression was live got persisted with progress=0. This migration re-syncs
# them to 25% -- Processing/Completed were never affected, but included for
# completeness/safety.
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
    # Nothing meaningful to revert to -- see 0004's noop_reverse.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0005_alter_client_phone_number"),
    ]

    operations = [
        migrations.RunPython(recompute_progress, noop_reverse),
    ]
