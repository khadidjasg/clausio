from celery import shared_task


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_deposit_task(self, deposit_id: int):
    """Tache asynchrone Celery : lance le pipeline complet pour un depot donne."""
    from core.services.pipeline import run_processing_pipeline

    try:
        run_processing_pipeline(deposit_id)
    except Exception as exc:
        raise self.retry(exc=exc) from exc
