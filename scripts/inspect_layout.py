"""Inspect the layout of every CNBV workbook in data/raw/.

Exploratory helper for the source assessment: checks that each quarter
keeps the same sheets, header position and sector blocks before any
extraction rule is written.
"""

from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
SHEET = "BD Infraestructura Edo"
SECTOR_ROW = 9  # 0-based row with the sector labels (top header level)
HEADER_ROW = 11  # 0-based row with the metric names (bottom header level)


def inspect(path: Path) -> list[str]:
    """Print a compact layout summary of one workbook and return its sheet names."""
    xls = pd.ExcelFile(path)
    raw = pd.read_excel(xls, sheet_name=SHEET, header=None)

    sectors = raw.iloc[SECTOR_ROW].dropna()
    headers = raw.iloc[HEADER_ROW].dropna()
    data = raw.iloc[HEADER_ROW + 1 :].dropna(how="all")
    state_col = headers[headers == "Estado"].index[0]

    print(f"\n== {path.name}")
    print(f"sheets: {len(xls.sheet_names)} | '{SHEET}' shape: {raw.shape}")
    print(f"sector blocks (column, label): {list(sectors.items())}")
    print(
        f"header columns: {len(headers)} | first: {headers.iloc[0]!r} | last: {headers.iloc[-1]!r}"
    )
    print(f"data rows: {len(data)} | last 2 labels: {data[state_col].tail(2).tolist()}")
    return xls.sheet_names


def main() -> None:
    files = sorted(RAW_DIR.glob("*.xlsx"))
    reference = None
    for path in files:
        sheets = inspect(path)
        if reference is None:
            reference = sheets
        elif sheets != reference:
            print(
                f"!! sheet list differs from {files[0].name}: {set(sheets) ^ set(reference)}"
            )


if __name__ == "__main__":
    main()
