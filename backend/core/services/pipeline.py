"""
Orchestration du pipeline de traitement d'un depot :
transcription -> extraction -> generation du cahier des charges.
Les vues Django restent fines et appellent uniquement ces fonctions.
"""


def launch_processing_pipeline(deposit_id: int) -> None:
    from apps.deposits.tasks import process_deposit_task

    process_deposit_task.delay(deposit_id)


def run_processing_pipeline(deposit_id: int) -> None:
    """Version synchrone, appelee par la tache Celery. Separee pour rester testable sans Celery."""
    from apps.deposits.models import Deposit
    from core.domain.spec_sections import SpecDocument
    from core.infrastructure.ai_client import (
        get_default_text_client,
        get_default_transcription_client,
    )

    deposit = Deposit.objects.select_related("project").get(id=deposit_id)
    deposit.status = Deposit.Status.TRANSCRIBING
    deposit.save(update_fields=["status"])

    if deposit.source_type in (Deposit.SourceType.AUDIO, Deposit.SourceType.VIDEO):
        transcription_client = get_default_transcription_client()
        deposit.transcript = transcription_client.transcribe(deposit.file.path)
    else:
        deposit.transcript = deposit.raw_text

    deposit.status = Deposit.Status.TRANSCRIBED
    deposit.save(update_fields=["transcript", "status"])

    text_client = get_default_text_client()
    schema_hint = str(SpecDocument().to_dict())
    generated = text_client.generate_structured(
        prompt=(
            f"A partir de cet echange avec un client, redige un cahier des charges "
            f":\n\n{deposit.transcript}"
        ),
       schema_hint=schema_hint,
    )
    _save_specification(deposit.project_id, generated)


def _save_specification(project_id: int, content: dict) -> None:
    from apps.specs.models import Specification, SpecRevision

    spec, _ = Specification.objects.update_or_create(
        project_id=project_id,
        defaults={"content": content},
    )
    SpecRevision.objects.create(
        specification=spec,
        origin=SpecRevision.Origin.AI_GENERATED,
        content_snapshot=content,
    )
