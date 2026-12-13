# Source Assessment: CNBV Financial Inclusion Database

- **Assessed by:** Adrián Yeudiel Galindo Gómez
- **Date:** 2026-12-12 (updated 2026-12-13: provider notes, section 8)
- **Verdict:** ✅ **VIABLE WITH CONDITIONS** (see sections 7 and 8)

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
| Provider adjustments (discarded or repeated bank data) | Totals are complete in form but not in content; automated checks still pass | Review the `Ficha técnica` of every load and record the in-scope adjustments (section 8). |
| Banks entering or leaving the system | Quarter-on-quarter changes mix real growth with changes in the set of banks | Record bank movements per period (section 8) and mention them next to any comparison. |

**Conditions for ingestion** (they become the rules in `config/rules.yaml`, stage 2):

1. Sheet, header rows and sector block are found by name, and the expected columns are present.
2. Exactly 34 rows, including `Nacional` and `No identificado`.
3. `Clave Estado` unique, with values 1–32 for states and 99 for `No identificado`.
4. No nulls and no negatives in metric columns, after mapping `"No aplica"` to null where allowed.
5. Detail rows reconcile with `Nacional` in every additive metric.
6. Ratio columns match their formula within a tolerance of 0.0001.
7. The file's period and SHA-256 are new compared with previous loads.
8. **Manual:** before publishing a load, a person reviews the `Ficha técnica` sheet and records the adjustments and bank movements that affect commercial banking (section 8).

## 8. Provider notes (`Ficha técnica` sheet)

Every workbook includes a `Ficha técnica` sheet with the data sources, the changes in the set of institutions, and the adjustments the CNBV made to the data reported by each institution. It was reviewed for all 5 periods on 2026-12-13. Only entries for commercial banks are in scope; they are the institutions whose CASFIM code starts with `040` (the code prefix was inferred from the institution names, not from an official catalog).

None of the issues below can be detected by the automated checks: the detail rows still reconcile with `Nacional`, and there are no nulls or negatives. A certified load is therefore **structurally valid, with the known provider caveats listed here.**

### 8.1 Data origin

- Infrastructure and transaction figures come from CNBV regulatory report **R24 B-2422**. For 2026-03, the sheet gives 2026-09-14 as its update date.
- The sheet does **not** define "adult population" or name the source of the population figures. This remains an open question for the publisher.

### 8.2 Adjustments to commercial bank data

- **Pagatodo (040148): ATM transactions discarded, in all 5 periods.**
  - Affects `Transacciones en cajeros automáticos`: the commercial banking total is understated (completeness).
  - The gap is the same in every period, so quarter-on-quarter changes are less affected than absolute levels.
- **BBVA (040012): POS terminals repeated from the previous quarter, in 2026-03 only.**
  - Affects `TPV`: BBVA's 2026-03 figure is not a new measurement (timeliness), so its change from 2025-12 to 2026-03 shows as zero.
  - Open question: the note only names POS terminals; it is unknown whether `Establecimientos con TPV` or `Transacciones en TPV` were also repeated.
- **Intercam Banco (040136): ATMs not broken down by type, from 2025-03 to 2025-12.** Low risk: the dataset uses the ATM total, not the breakdown.
- **Banco Base (040145): ATMs not broken down by type, in 2025-12 and 2026-03.** Low risk, for the same reason.
- **Kapital (040128): non-revolving credit repeated from the previous quarter, in 2025-12.** Out of scope: credit figures are in another sheet.

### 8.3 Changes in the set of commercial banks

- **2025-03:** Hey Banco started operations (2025-02-12).
- **2025-06:** no movements.
- **2025-09:** Kapital changed its legal name (2025-08-28). Same bank, so the set does not change.
- **2025-12:** CIBanco's license was revoked (2025-10-09); Revolut Bank started operations (2025-11-03); Banfeliz changed its legal name (2025-11-28).
- **2026-03:** Banco Plata started operations (2026-03-17).

Impact: part of any quarter-on-quarter change in commercial banking can come from banks entering or leaving, not from growth (comparability).
