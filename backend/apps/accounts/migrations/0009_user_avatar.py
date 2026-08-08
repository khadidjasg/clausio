# Adds the avatar file field used by the profile picture upload
# (PATCH /auth/me/ with multipart/form-data, see UserSerializer.avatar).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_user_pending_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='avatar',
            field=models.FileField(blank=True, null=True, upload_to='avatars/%Y/%m/'),
        ),
    ]
