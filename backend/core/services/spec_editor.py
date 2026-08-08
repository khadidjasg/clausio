"""Editing the spec document via a natural-language instruction."""

from core.infrastructure.ai_client import get_default_text_client


def apply_ai_edit(specification, instruction: str):
    from apps.activity.services import log_activity
    from apps.specs.models import SpecRevision

    client = get_default_text_client()
    updated_content = client.generate_structured(
        prompt=(
            f"Here is the current spec document: {specification.content}\n\n"
            f"User instruction: {instruction}\n\n"
            "Return the full updated spec document, same JSON structure."
        ),
        schema_hint=str(specification.content),
    )

    specification.content = updated_content
    specification.version += 1
    specification.save(update_fields=["content", "version", "updated_at"])

    SpecRevision.objects.create(
        specification=specification,
        origin=SpecRevision.Origin.AI_EDIT,
        instruction=instruction,
        content_snapshot=updated_content,
    )

    project = specification.project
    log_activity(
        owner=project.owner,
        title="AI improved document",
        description=f"{project.name} · v{specification.version}",
        source="AI",
        project=project,
        client=project.client,
        specification=specification,
    )
    return specification
