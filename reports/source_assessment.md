# Source Assessment: CNBV Financial Inclusion Database

- **Assessed by:** Adrián Yeudiel Galindo Gómez
- **Date:** 2026-12-12
- **Verdict:** ✅ **VIABLE WITH CONDITIONS** (see section 7)

## 1. Source identification

- **Publisher:** Comisión Nacional Bancaria y de Valores (CNBV), Mexico's banking regulator.
- **Dataset:** Base de Datos de Inclusión Financiera (Financial Inclusion Database).
- **Landing page:** <https://www.gob.mx/cnbv/acciones-y-programas/bases-de-datos-de-inclusion-financiera>
- **File URL pattern:** `https://www.cnbv.gob.mx/Inclusi%C3%B3n/BasesDeDatos/Base_de_Datos_de_Inclusion_Financiera_{YYYYMM}.xlsx`
- **In scope:** sheet `BD Infraestructura Edo` (infrastructure by state), sector block `Banca múltiple` (commercial banking).
- **License / sensitivity:** public, aggregated data. No personal information.

## 2. Availability and access

- **Frequency:** quarterly (periods ending in March, June, September and December).
- **Publication lag:** as of 2026-12-11, the latest published period is 2026-03.
- **Format:** Excel (`.xlsx`), about 7 MB per file, 19 sheets per workbook.
- **Automated download:** ⚠️ fails. The server presents an incomplete TLS certificate chain, so `curl` stops with error 60 (`unable to get local issuer certificate`). Browsers succeed because they fetch the missing intermediate certificate themselves.

## 3. Files assessed

| Period | Role | SHA-256 |
|:--|:--|:--|
| 2025-03 | History | `b5eb0bebce60d1e5cd6de14aa5a26b927193b5c8331bdec8a94fd56684d93ce7` |
| 2025-06 | History | `156b87dbe43f967ca9ceda93cf275922e2c5ae4f92d2d5af0ee2ddea3029df3a` |
| 2025-09 | History | `812ac02d28a2686c686f3d4dfec35bff9ad3f523c57fd511283fab0fe9b791ed` |
| 2025-12 | History | `326ff91f32999845a9f0e68cd2614c6839f8a6a6ff105cd6411292252b7b6755` |
| 2026-03 | First new load | `5a0b80e14aae8c3d92d3c35bf206ee67b978bbcd7aed96764080bda6572b19ce` |

## 4. Structure (`scripts/inspect_layout.py`)

- **Stable across all 5 periods:** same 19 sheets, same sheet shape (46 × 47), same header rows and same column positions.
- **Two-level header:** sector labels on row 10 and metric names on row 12 (Excel numbering). The sector label only appears in the first column of each block.
- **Six blocks:** Información general, Todos los sectores, Banca múltiple, Banca de desarrollo, SOCAP and SOFIPO. The same metric names repeat in every sector block.
- **Hidden characters:** metric headers contain line breaks (for example `"Sucursales\nNúmero"`).
- **Rows:** 34 data rows = 32 states + `No identificado` (unassigned) + `Nacional` (national total).

## 5. Data quality (`data_ingestion_certification.profiling`)

Results were identical in all 5 periods.

- **Completeness:** 0 nulls in the 16 in-scope columns.
- **Validity:** 0 negative values. State keys (`Clave Estado`) run from 1 to 32 with no duplicates.
- **Reconciliation:** the sum of all detail rows equals the `Nacional` row exactly (difference = 0) in the 12 additive metrics.
- **Derived column:** `% Población adulta` equals `Población adulta / Población total` in every row with population (difference = 0).

## 6. Special values and conventions

- `Clave Estado = 99` identifies the `No identificado` row.
- `Región = "No aplica"` on the `No identificado` row, and blank on the `Nacional` row.
- `% Población adulta = "No aplica"` (text) on the `No identificado` row, because its population is 0.
- `% Población adulta` is a ratio, so it is **not additive**: it must be excluded from sum-based reconciliation.

## 7. Risks, mitigations and conditions

| Risk | Impact | Mitigation |
|:--|:--|:--|
| Incomplete TLS chain on the publisher's server | Automated download fails | Manual download plus SHA-256 recorded in the audit log, or pin the intermediate certificate explicitly. Never disable TLS verification. |
| Layout locked to fixed rows and blocks | A future layout change would silently shift columns | Locate blocks and columns by name, and validate the expected schema on every load. |
| Text values inside numeric columns | Type errors or silent coercion | Map known codes (`"No aplica"`) to null explicitly and reject any other non-numeric value. |
| Non-additive ratio columns | False reconciliation failures | Validate ratios by formula, not by sum. |
| Re-delivery of an old file | A stale period loaded as new | Check the period in the file name and compare the hash against previous loads. |

**Conditions for ingestion** (they become the rules in `config/rules.yaml`, stage 2):

1. Sheet, header rows and sector block are found by name, and the expected columns are present.
2. Exactly 34 rows, including `Nacional` and `No identificado`.
3. `Clave Estado` unique, with values 1–32 for states and 99 for `No identificado`.
4. No nulls and no negatives in metric columns, after mapping `"No aplica"` to null where allowed.
5. Detail rows reconcile with `Nacional` in every additive metric.
6. Ratio columns match their formula within a tolerance of 0.0001.
7. The file's period and SHA-256 are new compared with previous loads.
