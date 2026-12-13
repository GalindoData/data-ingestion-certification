"""Profile the commercial banking block of a CNBV financial inclusion workbook.

Usage:
    uv run python -m data_ingestion_certification.profiling [WORKBOOK ...]

Without arguments, every workbook in data/raw/ is profiled. A Markdown
profile per workbook is written to reports/profiling/.
"""

import sys
from numbers import Number
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
REPORT_DIR = Path("reports/profiling")

SHEET = "BD Infraestructura Edo"
SECTOR_ROW = 9  # 0-based row with the sector labels (top header level)
HEADER_ROW = 11  # 0-based row with the metric names (bottom header level)
GENERAL_BLOCK = "Información general"
SECTOR = "Banca múltiple"
KEY = "Clave Estado"
LABEL = "Estado"
TEXT_COLUMNS = ["Región", "Estado"]
TOTAL_LABEL = "Nacional"
UNASSIGNED_LABEL = "No identificado"
# Ratio columns are not additive: they are recomputed from their parts.
DERIVED = {"% Población adulta": ("Población adulta", "Población total")}
TOLERANCE = 1e-4


def clean_name(value: object) -> str:
    """Collapse line breaks and repeated spaces in a header cell."""
    return " ".join(str(value).split())


def load_block(path: Path, sector: str = SECTOR) -> pd.DataFrame:
    """Return the general-info columns plus one sector block, located by name."""
    raw = pd.read_excel(path, sheet_name=SHEET, header=None)

    # The sector label only appears in the first column of its block,
    # so forward-fill it to tag every column with the block it belongs to.
    block_of = raw.iloc[SECTOR_ROW].ffill()
    header = raw.iloc[HEADER_ROW]

    wanted = [
        col
        for col in raw.columns
        if block_of[col] in (GENERAL_BLOCK, sector) and pd.notna(header[col])
    ]
    df = raw.iloc[HEADER_ROW + 1 :][wanted].dropna(how="all")
    df.columns = [clean_name(header[col]) for col in wanted]
    return df.reset_index(drop=True)


def profile_columns(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: type, nulls, non-numeric values, range and negatives."""
    rows = []
    for name in df.columns:
        values = df[name]
        nulls = int(values.isna().sum())
        if name in TEXT_COLUMNS:
            rows.append(
                {
                    "column": name,
                    "kind": "text",
                    "nulls": nulls,
                    "non_numeric": None,
                    "min": None,
                    "max": None,
                    "negatives": None,
                    "distinct": int(values.nunique()),
                }
            )
            continue
        numbers = pd.to_numeric(values, errors="coerce")
        rows.append(
            {
                "column": name,
                "kind": "numeric",
                "nulls": nulls,
                "non_numeric": int(numbers.isna().sum()) - nulls,
                "min": numbers.min(),
                "max": numbers.max(),
                "negatives": int((numbers < 0).sum()),
                "distinct": int(numbers.nunique()),
            }
        )
    return pd.DataFrame(rows)


def non_numeric_values(df: pd.DataFrame) -> pd.DataFrame:
    """List the cells of numeric columns that cannot be read as numbers."""
    found = []
    for name in df.columns:
        if name in TEXT_COLUMNS:
            continue
        values = df[name]
        bad = values.notna() & pd.to_numeric(values, errors="coerce").isna()
        for idx in df.index[bad]:
            found.append(
                {"column": name, "row": df.at[idx, LABEL], "value": repr(values[idx])}
            )
    return pd.DataFrame(found, columns=["column", "row", "value"])


def derived_check(df: pd.DataFrame) -> pd.DataFrame:
    """Check that each ratio column equals numerator / denominator per row."""
    rows = []
    for ratio, (num, den) in DERIVED.items():
        actual = pd.to_numeric(df[ratio], errors="coerce")
        numerator = pd.to_numeric(df[num], errors="coerce")
        denominator = pd.to_numeric(df[den], errors="coerce")
        valid = denominator > 0
        expected = numerator[valid] / denominator[valid]
        diff = (actual[valid] - expected).abs()
        rows.append(
            {
                "column": ratio,
                "formula": f"{num} / {den}",
                "rows_checked": int(valid.sum()),
                "max_abs_difference": diff.max(),
                "rows_over_tolerance": int((diff > TOLERANCE).sum()),
            }
        )
    return pd.DataFrame(rows)


def fmt(value: object) -> object:
    """Readable numbers for the report: thousands separators, no scientific notation."""
    if isinstance(value, bool) or not isinstance(value, Number):
        return value
    if pd.isna(value):
        return ""
    if float(value).is_integer():
        return f"{value:,.0f}"
    return f"{value:,.6f}"


def to_md(table: pd.DataFrame, index: bool = False) -> str:
    """Render a DataFrame as a Markdown table with readable numbers."""
    return table.map(fmt).to_markdown(index=index, disable_numparse=True)


def control_total_check(df: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    """Compare the sum of every non-total row against the 'Nacional' row."""
    is_total = df[LABEL] == TOTAL_LABEL
    detail = df.loc[~is_total, metrics].apply(pd.to_numeric, errors="coerce").sum()
    total = df.loc[is_total, metrics].apply(pd.to_numeric, errors="coerce").iloc[0]
    return pd.DataFrame(
        {"sum_of_rows": detail, "nacional": total, "difference": detail - total}
    )


def profile(path: Path) -> str:
    """Build the Markdown profile of one workbook."""
    df = load_block(path)
    # Ranges are profiled on detail rows only; the total row would hide them.
    columns = profile_columns(df[df[LABEL] != TOTAL_LABEL])
    states = df[~df[LABEL].isin([TOTAL_LABEL, UNASSIGNED_LABEL])]
    metrics = [c for c in df.columns if c not in TEXT_COLUMNS + [KEY, *DERIVED]]
    totals = control_total_check(df, metrics)
    labels = set(df[LABEL])

    lines = [
        f"# Profile: {path.name}",
        "",
        f"- Sheet: `{SHEET}` | sector block: `{SECTOR}`",
        f"- Rows: {len(df)} ({len(states)} states + special rows) | columns: {len(df.columns)}",
        f"- Row '{TOTAL_LABEL}' present: {TOTAL_LABEL in labels}",
        f"- Row '{UNASSIGNED_LABEL}' present: {UNASSIGNED_LABEL in labels}",
        f"- Duplicate `{KEY}` among states: {int(states[KEY].duplicated().sum())}",
        f"- `{KEY}` range among states: {states[KEY].min()} to {states[KEY].max()}",
        "",
        "## Columns",
        "",
        to_md(columns),
        "",
        "## Non-numeric values in numeric columns",
        "",
        to_md(non_numeric_values(df)),
        "",
        "## Control total (rows vs. Nacional, additive metrics only)",
        "",
        to_md(totals, index=True),
        "",
        "## Derived columns (ratio = numerator / denominator)",
        "",
        to_md(derived_check(df)),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    files = [Path(arg) for arg in args] or sorted(RAW_DIR.glob("*.xlsx"))
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    for path in files:
        report = profile(path)
        out = REPORT_DIR / f"{path.stem}.md"
        out.write_text(report, encoding="utf-8")
        print(report if len(files) == 1 else f"written {out}")


if __name__ == "__main__":
    main()
