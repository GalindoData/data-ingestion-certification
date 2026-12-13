"""Catalog tests with a fake Gemini client: no API key or network needed."""

import json
from types import SimpleNamespace

import pytest
import yaml

from data_ingestion_certification import catalog
from data_ingestion_certification.certify import certify
from data_ingestion_certification.extract import load_rules


class FakeClient:
    """Mimics client.models.generate_content and returns one proposal per column."""

    def __init__(self, columns: list[str]) -> None:
        fields = [
            {
                "column": c,
                "description_en": f"Meaning of {c}.",
                "description_es": f"Significado de {c}.",
                "unit": "count",
            }
            for c in columns
        ]
        text = json.dumps({"fields": fields})
        self.models = SimpleNamespace(
            generate_content=lambda **_: SimpleNamespace(text=text)
        )


@pytest.fixture
def drafted(make_workbook):
    """A certified load plus a draft catalog produced by the fake client."""
    entry = certify(make_workbook(), load_rules())
    assert entry["status"] == "CERTIFIED"
    columns = ["period", *[c["name"] for c in load_rules()["schema"]]]
    catalog.draft(client=FakeClient(columns))
    return catalog.CATALOG_YAML


def test_draft_marks_every_field_as_proposed(drafted):
    document = yaml.safe_load(drafted.read_text(encoding="utf-8"))
    assert {f["status"] for f in document["fields"]} == {"proposed"}
    assert len(document["fields"]) == 17


def test_publish_refuses_unreviewed_fields(drafted):
    with pytest.raises(ValueError, match="awaiting human approval"):
        catalog.publish()


def test_publish_after_human_approval(drafted):
    document = yaml.safe_load(drafted.read_text(encoding="utf-8"))
    for field in document["fields"]:
        field.update(status="approved", reviewer="Test Reviewer")
    drafted.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")
    assert "Test Reviewer" in catalog.publish().read_text(encoding="utf-8")


def test_draft_does_not_overwrite_reviews(drafted):
    with pytest.raises(FileExistsError):
        catalog.draft(client=FakeClient([]))
