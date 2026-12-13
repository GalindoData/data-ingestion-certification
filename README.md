# Data Ingestion Certification & Catalog

> 🚧 **Work in progress** — target completion: December 15, 2026.

Pipeline that evaluates, certifies and catalogs a public banking data source
before it enters a Data Lake, using real data from Mexico's National Banking
and Securities Commission (CNBV).

## Roadmap

- [x] Stage 0 — Project setup (uv, Git, folder structure)
- [x] Stage 1 — Source assessment: data profiling and viability report
- [x] Stage 2 — Extraction and quality rules in YAML
- [x] Stage 3 — Ingestion certification (CERTIFIED / REJECTED) with audit log
- [x] Stage 4 — Data dictionary drafted with the Gemini API and approved by a human reviewer
- [ ] Stage 5 — One-command run, GitHub Actions CI and documentation

## Data source

[CNBV — Financial Inclusion Databases](https://www.gob.mx/cnbv/acciones-y-programas/bases-de-datos-de-inclusion-financiera),
sheet `BD Infraestructura Edo`, commercial banking sector (*Banca múltiple*).
Quarters 2025-03 to 2025-12 as history; 2026-03 as the first new load to certify.

Raw files are not versioned. Each run records the source URL and the file's
SHA-256 hash for traceability.
