# Data Ingestion Certification & Catalog

[![CI](https://github.com/GalindoData/data-ingestion-certification/actions/workflows/ci.yml/badge.svg)](https://github.com/GalindoData/data-ingestion-certification/actions/workflows/ci.yml)

*[Versión en español](README.es.md)*

A Python pipeline that decides whether an external data file is fit to enter a
Data Lake: it profiles the source, certifies every load against declarative
quality rules, keeps an audit trail, and publishes a data dictionary drafted
with the Gemini API and approved by a person. It runs on real public data from
Mexico's banking regulator (CNBV).

## Why

External files change without notice: a moved column, a repeated quarter, a
total that no longer adds up. If they are loaded as they arrive, the error
reaches every report built on top of them. This project puts a gate in front of
the Data Lake: a load is only published when it passes the rules, and every
decision is recorded.

## What it does

```mermaid
flowchart LR
    A[CNBV workbook<br>data/raw] --> B[Profiling]
    B --> C[Certification<br>9 checks]
    C -->|CERTIFIED| D[data/certified<br>typed CSV]
    C -->|REJECTED| E[data/rejected<br>quarantine]
    C --> F[logs/audit_log.jsonl]
    D --> G[Catalog draft<br>Gemini API]
    G --> H[Human review]
    H --> I[catalog/data_dictionary.md]
```

1. **Source assessment.** Profiling of five quarters and a written viability
   report: [reports/source_assessment.md](reports/source_assessment.md).
2. **Rules as configuration.** Schema, keys, ranges, nulls and control totals
   live in [config/rules.yaml](config/rules.yaml), not in the code.
3. **Certification.** Each workbook gets one of three statuses:
   - `CERTIFIED`: all 9 checks pass; a typed CSV goes to `data/certified/`.
   - `REJECTED`: any check fails; the file is copied to `data/rejected/`
     (quarantine) with a report of the failed rules.
   - `DUPLICATE`: the same file (same SHA-256) was already certified; nothing
     is processed again.
4. **Audit log.** Every decision is appended to `logs/audit_log.jsonl`: time,
   file hash, rules hash, source URL, status and failed rules.
5. **AI-assisted catalog.** The Gemini API drafts field descriptions; a person
   reviews and approves each field before the dictionary is published:
   [catalog/data_dictionary.md](catalog/data_dictionary.md).

## Results on real data

- Five quarters (2025-03 to 2026-03) of the CNBV Financial Inclusion Database,
  commercial banking sector: all **CERTIFIED**. Running the pipeline again
  returns five `DUPLICATE` statuses and writes nothing new (idempotency).
- Detail rows reconcile exactly with the national total in all 12 additive
  metrics, in every quarter.
- Reading the audit log revealed a bug: `DUPLICATE` entries did not keep the
  source URL. It was fixed, covered by a regression test, and the earlier log
  lines were left as they were (append-only).
- The provider's technical notes show caveats that no automated check can
  catch, such as one bank's ATM transactions discarded in every quarter and
  another bank's POS terminals repeated from the previous quarter. They are
  documented in section 8 of the
  [source assessment](reports/source_assessment.md).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/). Python 3.14 is installed by uv if
needed.

```bash
git clone https://github.com/GalindoData/data-ingestion-certification.git
cd data-ingestion-certification
uv sync
uv run pytest            # 13 tests with synthetic workbooks, no download needed
```

To run it on real data, download one or more quarterly workbooks from the
[CNBV page](https://www.gob.mx/cnbv/acciones-y-programas/bases-de-datos-de-inclusion-financiera)
into `data/raw/`, keeping their original names, then:

```bash
uv run dic run           # profiling + certification; exit code 1 if any load is rejected
uv run dic --help        # all commands
```

The catalog commands (`dic catalog-draft`, `dic catalog-publish`) are kept out
of `dic run` on purpose: a person must review the draft in between. The draft
needs a `GEMINI_API_KEY` environment variable.

## Design decisions

- **Gate, not a fixer.** The pipeline never corrects data; it accepts or
  rejects it and explains why.
- **Idempotent.** Loads are identified by their SHA-256, so running twice is
  safe.
- **A certifier must not crash.** Any extraction error becomes a `REJECTED`
  status with its reason.
- **Exit codes for automation.** `dic run` returns 0 or 1 so a scheduler or a
  CI job can act on the result.
- **Raw data is not versioned.** Traceability comes from the source URL and
  the file hash in the audit log. Tests build synthetic workbooks with the
  real layout, so CI needs no external data.

```
config/rules.yaml        quality rules
src/                     profiling, extraction, certification, catalog, CLI
tests/                   pytest suite with synthetic workbooks
reports/                 source assessment, profiling and certification reports
catalog/                 data dictionary (YAML for review, Markdown published)
logs/audit_log.jsonl     append-only audit trail
data/raw|certified|rejected   not versioned
```

## AI usage policy

- Only metadata and public sample values (column names, types, a few values of
  aggregated public data) are sent to the Gemini API. No raw files and no
  personal data.
- The model only proposes descriptions, using structured output validated with
  Pydantic. Every field starts as `proposed`.
- Publishing is blocked until a named person marks every field as `approved`.
- The API key is read from an environment variable and is never stored in the
  repository.

## Alignment with BCBS 239

[BCBS 239](https://www.bis.org/publ/bcbs239.htm) sets principles for risk data
aggregation in banks. This is a small portfolio project, so it is **aligned
with** some of those principles, not compliant with the standard:

- **Governance (principle 1):** written source assessment, rules kept as
  versioned configuration, and a data dictionary with human sign-off.
- **Data architecture (principle 2):** a single entry point and shared
  definitions of every field in the catalog.
- **Accuracy and integrity (principle 3):** schema and type checks,
  reconciliation against control totals, and an automated process instead of
  manual edits.
- **Completeness (principle 4):** row count, required special rows and null
  checks, plus documented provider gaps.
- **Timeliness (principle 5):** period check on every file, duplicate
  detection, and documented cases of data repeated from a previous quarter.

## Limitations and next steps

- The CNBV server has an incomplete TLS certificate chain, so files are
  downloaded manually. TLS verification is never disabled.
- Provider caveats need a manual review of the technical notes on each load.
- Next: turn the structure into a reusable project template, and explore
  Pandera for schema validation and dbt Core with DuckDB for the certified
  layer.

## Roadmap

- [x] Stage 0: Project setup (uv, Git, folder structure)
- [x] Stage 1: Source assessment: data profiling and viability report
- [x] Stage 2: Extraction and quality rules in YAML
- [x] Stage 3: Ingestion certification (CERTIFIED / REJECTED) with audit log
- [x] Stage 4: Data dictionary drafted with the Gemini API and approved by a human reviewer
- [x] Stage 5: One-command run, GitHub Actions CI and documentation

## Author

Adrián Yeudiel Galindo Gómez · [GitHub](https://github.com/GalindoData)
