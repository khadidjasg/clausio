"""
Enforces case-insensitive unique constraint on User.email.
Required by social_auth._find_or_create_user which assumes one email = one account.
Run cleanup_duplicate_emails.py before applying this migration if duplicates exist.
"""

import django.db.models.functions.text
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0009_user_avatar'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='user',
            constraint=models.UniqueConstraint(
                django.db.models.functions.text.Lower('email'),
                name='unique_email_ci',
            ),
        ),
    ]
