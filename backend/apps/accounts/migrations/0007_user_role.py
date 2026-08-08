# Generated manually to add the `role` field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_user_password_reset_code_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='role',
            field=models.CharField(
                blank=True,
                help_text='Freelancer, Agency, Project Manager, etc. Collected during onboarding.',
                max_length=100,
            ),
        ),
    ]
