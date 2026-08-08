# Adds the pending-email verification fields used by the "change email"
# flow: POST /auth/change-email/ then POST /auth/confirm-email-change/.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0007_user_role'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='pending_email',
            field=models.EmailField(blank=True, max_length=254, null=True),
        ),
        migrations.AddField(
            model_name='user',
            name='pending_email_code',
            field=models.CharField(blank=True, max_length=6, null=True),
        ),
        migrations.AddField(
            model_name='user',
            name='pending_email_code_expires_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
