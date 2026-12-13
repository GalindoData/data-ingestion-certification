"""AI-assisted data catalog: Gemini drafts, a human approves.

Usage:
    uv run python -m data_ingestion_certification.catalog draft
    uv run python -m data_ingestion_certification.catalog publish

draft    Sends the column names, types and a few sample values of the latest
         certified load to the Gemini API. Its proposals are written to
         catalog/data_dictionary.yaml with status "proposed".
publish  Renders catalog/data_dictionary.md, but only when a human reviewer
         has approved every field (status "approved" and a reviewer name).

Only metadata and public sample values are sent to the API, never a full file.
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml
from google import genai
from pydantic import BaseModel, Field

from data_ingestion_certification.extract import load_rules

CERTIFIED_DIR = Path("data/certified")
CATALOG_YAML = Path("catalog/data_dictionary.yaml")
CATALOG_MD = Path("catalog/data_dictionary.md")
MODEL = "gemini-3.8-flash"
SAMPLE_SIZE = 5


class FieldProposal(BaseModel):
    """What we ask Gemini to return for each column."""

    column: str = Field(description="Exact column name, unchanged.")
    description_en: str = Field(
        description="Business meaning in English, 1-2 sentences."
    )
    description_es: str = Field(
        description="Business meaning in Spanish, 1-2 sentences."
    )
    unit: str = Field(
        description="Unit of measure, e.g. count, people, ratio 0-1, code."
    )


class CatalogProposal(BaseModel):
    fields: list[FieldProposal]


def latest_certified() -> Path:
    """The most recent certified CSV (file names end in the period, so sorting works)."""
    files = sorted(CERTIFIED_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError("No certified load found. Run the certification first.")
    return files[-1]


def column_profiles(df: pd.DataFrame, rules: dict) -> list[dict]:
    """Name, declared type and up to SAMPLE_SIZE distinct state-level values per column."""
    types = {col["name"]: col["type"] for col in rules["schema"]}
    types["period"] = "text (YYYYMM)"
    rows = rules["rows"]
    special = [rows["total_label"], rows["unassigned_label"]]
    states = df[~df[rows["label_column"]].isin(special)]
    return [
        {
            "column": name,
            "type": types.get(name, "unknown"),
            "sample_values": [
                str(v) for v in states[name].dropna().unique()[:SAMPLE_SIZE]
            ],
        }
        for name in df.columns
    ]


def build_prompt(profiles: list[dict], rules: dict) -> str:
    """Context + instructions + the column list, in plain text."""
    context = (
        "You are a data steward documenting a dataset for a bank's official data catalog.\n"
        f"Dataset: {rules['dataset']}. Source: CNBV (Mexico's National Banking and "
        "Securities Commission), Financial Inclusion Database, sheet "
        "'BD Infraestructura Edo', commercial banking sector (Banca múltiple). "
        "One row per Mexican state per quarter, plus a 'No identificado' row "
        "(unassigned, key 99) and a 'Nacional' row with national totals.\n"
        "For every column below, write its business meaning. Use only what can be "
        "inferred from the name, type and samples. If something is uncertain, say so "
        "instead of guessing.\n\n"
    )
    return context + yaml.safe_dump(profiles, allow_unicode=True, sort_keys=False)


def draft(client: genai.Client | None = None) -> Path:
    """Ask Gemini for proposals and save them for human review."""
    if CATALOG_YAML.exists():
        raise FileExistsError(
            f"{CATALOG_YAML} exists. Delete it to request a new draft."
        )
    rules = load_rules()
    source = latest_certified()
    # numpy_nullable keeps integer columns with nulls as integers (1, not 1.0).
    data = pd.read_csv(source, dtype_backend="numpy_nullable")
    profiles = column_profiles(data, rules)

    client = client or genai.Client()  # reads GEMINI_API_KEY from the environment
    response = client.models.generate_content(
        model=MODEL,
        contents=build_prompt(profiles, rules),
        config={
            "response_mime_type": "application/json",
            "response_json_schema": CatalogProposal.model_json_schema(),
        },
    )
    proposal = CatalogProposal.model_validate_json(response.text)

    by_name = {f.column: f for f in proposal.fields}
    missing = [p["column"] for p in profiles if p["column"] not in by_name]
    if missing:
        raise ValueError(f"Gemini did not describe these columns: {missing}")

    entries = [
        {
            "column": p["column"],
            "type": p["type"],
            "unit": by_name[p["column"]].unit,
            "description_en": by_name[p["column"]].description_en,
            "description_es": by_name[p["column"]].description_es,
            "sample_values": p["sample_values"],
            "status": "proposed",
            "reviewer": None,
        }
        for p in profiles
    ]
    document = {
        "dataset": rules["dataset"],
        "owner": rules["owner"],
        "source_file": source.name,
        "generated_by": MODEL,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "fields": entries,
    }
    CATALOG_YAML.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_YAML.write_text(
        yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )
    return CATALOG_YAML


def publish() -> Path:
    """Render the approved dictionary as Markdown. Refuse if any field is unreviewed."""
    document = yaml.safe_load(CATALOG_YAML.read_text(encoding="utf-8"))
    pending = [
        f["column"]
        for f in document["fields"]
        if f.get("status") != "approved" or not f.get("reviewer")
    ]
    if pending:
        raise ValueError(f"Not published. Fields awaiting human approval: {pending}")

    reviewers = sorted({f["reviewer"] for f in document["fields"]})
    lines = [
        f"# Data dictionary: `{document['dataset']}`",
        "",
        f"- **Owner:** {document['owner']}",
        f"- **Source file profiled:** `{document['source_file']}`",
        f"- **Drafted by:** {document['generated_by']} ({document['generated_at']})",
        f"- **Reviewed and approved by:** {', '.join(reviewers)}",
        "",
        "AI-drafted descriptions are published only after human approval.",
        "",
    ]
    for f in document["fields"]:
        lines += [
            f"## `{f['column']}`",
            "",
            f"- **Type:** {f['type']} | **Unit:** {f['unit']}",
            f"- **Description:** {f['description_en']}",
            f"- **Descripción:** {f['description_es']}",
            f"- **Sample values:** {', '.join(f['sample_values'])}",
            "",
        ]
    CATALOG_MD.write_text("\n".join(lines), encoding="utf-8")
    return CATALOG_MD


def main() -> None:
    commands = {"draft": draft, "publish": publish}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(
            "Usage: python -m data_ingestion_certification.catalog {draft|publish}"
        )
    print(f"Written: {commands[sys.argv[1]]()}")


if __name__ == "__main__":
    main()
