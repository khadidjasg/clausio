from core.domain.spec_sections import SpecDocument


def test_spec_document_to_dict_contains_all_sections():
    doc = SpecDocument()
    result = doc.to_dict()

    assert "objectives" in result
    assert "scope" in result
    assert "timeline" in result
    assert result["objectives"]["title"] == "Objectives"


def test_spec_document_from_dict_restores_content():
    data = {"objectives": {"title": "Objectives", "content": "Automate quote generation"}}
    doc = SpecDocument.from_dict(data)

    assert doc.objectives.content == "Automate quote generation"
