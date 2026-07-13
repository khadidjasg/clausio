from unittest.mock import MagicMock, patch

import pytest

from apps.clients.models import Client, Project
from apps.specs.models import Specification
from core.services.spec_editor import apply_ai_edit


@pytest.mark.django_db
def test_apply_ai_edit_updates_content_and_increments_version(user):
    client = Client.objects.create(owner=user, name="Client test")
    project = Project.objects.create(owner=user, client=client, title="Projet test")
    spec = Specification.objects.create(project=project, content={"objectives": {"content": "v1"}})

    fake_client = MagicMock()
    fake_client.generate_structured.return_value = {"objectives": {"content": "v2, plus formel"}}

    with patch("core.services.spec_editor.get_default_text_client", return_value=fake_client):
        updated = apply_ai_edit(spec, "rends ca plus formel")

    assert updated.content["objectives"]["content"] == "v2, plus formel"
    assert updated.version == 2
    assert updated.revisions.count() == 1
