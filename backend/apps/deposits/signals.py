"""
File cleanup for deposits.

`Deposit.project` is `on_delete=models.CASCADE`, so deleting a Project
already removes the Deposit ROWS. What it does NOT do is remove the actual
audio/video FILES from storage -- Django's CASCADE only cleans up the
database, never the files a FileField points at. Left alone, every deleted
project/deposit leaves its uploaded file orphaned on disk forever.

This listens on post_delete (fires for direct `Deposit.delete()` calls AND
for deposits removed as part of a cascaded `Project.delete()` -- Django's
deletion collector sends the signal per-instance in both cases) and removes
the file from storage right after the row is gone.
"""

import logging

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Deposit

logger = logging.getLogger(__name__)


@receiver(post_delete, sender=Deposit)
def delete_deposit_file_from_storage(sender, instance, **kwargs):
    if not instance.file:
        return
    try:
        # save=False: the model row is already gone, there's nothing left
        # to save back.
        instance.file.delete(save=False)
    except Exception:
        # Storage backend hiccup shouldn't block/rollback the deletion
        # that already happened in the database -- log and move on.
        logger.warning(
            "Could not delete file %s for removed deposit %s",
            instance.file.name,
            instance.pk,
            exc_info=True,
        )
