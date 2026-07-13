"""Edition du cahier des charges via une instruction en langage naturel ('rends la section X plus formelle')."""


def apply_ai_edit(specification, instruction: str):
    from apps.specs.models import SpecRevision
    from core.infrastructure.ai_client import get_default_text_client

    client = get_default_text_client()
    updated_content = client.generate_structured(
        prompt=(
            f"Voici le cahier des charges actuel : {specification.content}\n\n"
            f"Instruction de l'utilisateur : {instruction}\n\n"
            "Retourne le cahier des charges complet mis a jour, meme structure JSON."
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
    return specification
