"""Extract the in-scope block of a CNBV workbook, driven by config/rules.yaml.

Usage:
    uv run python -m data_ingestion_certification.extract WORKBOOK

Extraction only locates, cleans and labels the data. It does not judge it:
validating the result against the rules is the job of the certification step.
"""

import re
import sys
from pathlib import Path

import pandas as pd
import yaml

RULES_PATH = Path("config/rules.yaml")


def load_rules(path: Path = RULES_PATH) -> dict:
    """Read the YAML rules file into a Python dictionary."""
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def clean_name(value: object) -> str:
    """Collapse line breaks and repeated spaces in a header cell."""
    return " ".join(str(value).split())


def parse_period(path: Path, rules: dict) -> str:
    """Read the period (YYYYMM) from the file name, or fail if it does not match."""
    match = re.fullmatch(rules["source"]["file_pattern"], path.name)
    if match is None:
        raise ValueError(f"Unexpected file name: {path.name}")
    return match["period"]


def extract(path: Path, rules: dict) -> pd.DataFrame:
    """Return the configured blocks with clean headers, null tokens and a period column."""
    cfg = rules["extraction"]
    raw = pd.read_excel(path, sheet_name=cfg["sheet"], header=None)

    # Tag every column with its block: the label only sits in the first column.
    block_of = raw.iloc[cfg["sector_row"]].ffill()
    header = raw.iloc[cfg["header_row"]]
    wanted = [
        col
        for col in raw.columns
        if block_of[col] in cfg["blocks"] and pd.notna(header[col])
    ]

    df = raw.iloc[cfg["header_row"] + 1 :][wanted].dropna(how="all")
    df.columns = [clean_name(header[col]) for col in wanted]
    df = df.map(lambda v: v.strip() if isinstance(v, str) else v)
    df = df.replace(cfg["null_tokens"], pd.NA)
    df.insert(0, "period", parse_period(path, rules))
    return df.reset_index(drop=True)


def main() -> None:
    path = Path(sys.argv[1])
    rules = load_rules()
    df = extract(path, rules)
    print(f"{path.name}: {df.shape[0]} rows x {df.shape[1]} columns")
    print("\nColumns:")
    for name in df.columns:
        print(f"  - {name}")
    print("\nLast 3 rows (first 6 columns):")
    print(df.iloc[-3:, :6].to_markdown(index=False))


if __name__ == "__main__":
    main()
