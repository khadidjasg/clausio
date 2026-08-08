import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0004_recompute_project_progress"),
        ("editor", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="activedraft",
            name="project",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="active_drafts",
                to="clients.project",
            ),
        ),
    ]
