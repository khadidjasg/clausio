"""
Orchestrates the processing pipeline for a deposit:
transcription -> extraction -> spec document generation.
Django views stay thin and only call these functions.
"""


def launch_processing_pipeline(deposit_id: int) -> None:
    from apps.deposits.tasks import process_deposit_task

    process_deposit_task.delay(deposit_id)


def run_processing_pipeline(deposit_id: int) -> None:
    """Synchronous version, called by the Celery task.
    Kept separate to stay testable without Celery."""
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
            f"Based on this exchange with a client, draft a spec document "
            f":\n\n{deposit.transcript}"
        ),
       schema_hint=schema_hint,
    )
    _save_specification(deposit.project_id, generated)


def _save_specification(project_id: int, content: dict) -> None:
    from apps.activity.services import log_activity
    from apps.clients.models import Project
    from apps.specs.models import Specification, SpecRevision

    is_new = not Specification.objects.filter(project_id=project_id).exists()

    spec, _ = Specification.objects.update_or_create(
        project_id=project_id,
        defaults={"content": content},
    )
    SpecRevision.objects.create(
        specification=spec,
        origin=SpecRevision.Origin.AI_GENERATED,
        content_snapshot=content,
    )

    project = Project.objects.select_related("client", "owner").get(id=project_id)
    log_activity(
        owner=project.owner,
        title="Specification generated" if is_new else "Specification regenerated",
        description=f"{project.name} · {len(content) if isinstance(content, dict) else 0} sections",
        source="AI",
        project=project,
        client=project.client,
        specification=spec,
    )
