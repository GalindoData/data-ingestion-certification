"""Certify CNBV workbooks against config/rules.yaml.

Usage:
    uv run python -m data_ingestion_certification.certify [WORKBOOK ...]

Without arguments, every workbook in data/raw/ is processed in order.
For each file the result is one of:

- CERTIFIED: every rule passed. A clean, typed CSV goes to data/certified/.
- REJECTED: at least one rule failed. A copy of the raw file goes to
  data/rejected/ for investigation. Nothing is deleted.
- DUPLICATE: the exact same file (same SHA-256) was already certified.
  Nothing is written, so running twice is safe (idempotent).

Every run appends one line per file to logs/audit_log.jsonl and writes a
Markdown report to reports/certification/.
"""

import hashlib
import json
import shutil
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from data_ingestion_certification.extract import (
    RULES_PATH,
    extract,
    load_rules,
    parse_period,
)

RAW_DIR = Path("data/raw")
CERTIFIED_DIR = Path("data/certified")
REJECTED_DIR = Path("data/rejected")
REPORT_DIR = Path("reports/certification")
AUDIT_LOG = Path("logs/audit_log.jsonl")

DTYPES = {"integer": "Int64", "ratio": "Float64", "text": "string"}


@dataclass
class CheckResult:
    """Outcome of one rule: its name, whether it passed and a human-readable detail."""

    rule: str
    passed: bool
    detail: str


# --- Helpers -----------------------------------------------------------------


def sha256(path: Path) -> str:
    """Fingerprint of the file, read in chunks so large files fit in memory."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_audit_log() -> list[dict]:
    """Return every previous audit entry (empty list on the first run)."""
    if not AUDIT_LOG.exists():
        return []
    with AUDIT_LOG.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def columns_of_type(rules: dict, kind: str) -> list[str]:
    return [col["name"] for col in rules["schema"] if col["type"] == kind]


# --- Checks: each one returns a CheckResult -----------------------------------


def check_schema(df: pd.DataFrame, rules: dict) -> CheckResult:
    expected = [col["name"] for col in rules["schema"]]
    actual = [col for col in df.columns if col != "period"]
    missing = [c for c in expected if c not in actual]
    extra = [c for c in actual if c not in expected]
    if missing or extra:
        return CheckResult("schema", False, f"missing={missing} extra={extra}")
    if actual != expected:
        return CheckResult("schema", False, "columns present but in a different order")
    return CheckResult("schema", True, f"{len(expected)} expected columns, in order")


def check_types(df: pd.DataFrame, rules: dict) -> CheckResult:
    problems = []
    for col in rules["schema"]:
        values = df[col["name"]]
        present = values.notna()
        if col["type"] == "text":
            bad = present & ~values.map(lambda v: isinstance(v, str))
        else:
            numbers = pd.to_numeric(values, errors="coerce")
            bad = present & numbers.isna()
            if col["type"] == "integer":
                bad |= present & (numbers % 1 != 0)
            if col["type"] == "ratio":
                bad |= present & ((numbers < 0) | (numbers > 1))
        if bad.any():
            problems.append(f"{col['name']}: {int(bad.sum())} invalid")
    return CheckResult(
        "types", not problems, "; ".join(problems) or "all values match their type"
    )


def check_row_count(df: pd.DataFrame, rules: dict) -> CheckResult:
    expected = rules["rows"]["expected_count"]
    return CheckResult(
        "row_count", len(df) == expected, f"{len(df)} rows (expected {expected})"
    )


def check_special_rows(df: pd.DataFrame, rules: dict) -> CheckResult:
    labels = df[rules["rows"]["label_column"]].value_counts()
    problems = [
        f"'{label}' appears {int(labels.get(label, 0))} times"
        for label in (rules["rows"]["total_label"], rules["rows"]["unassigned_label"])
        if labels.get(label, 0) != 1
    ]
    return CheckResult(
        "special_rows",
        not problems,
        "; ".join(problems) or "total and unassigned rows present once",
    )


def check_key(df: pd.DataFrame, rules: dict) -> CheckResult:
    cfg, rows = rules["rules"]["key"], rules["rows"]
    keys = pd.to_numeric(df[cfg["column"]], errors="coerce")
    label = df[rows["label_column"]]
    is_state = ~label.isin([rows["total_label"], rows["unassigned_label"]])
    low, high = cfg["state_range"]
    problems = []
    if cfg["unique"] and keys.dropna().duplicated().any():
        problems.append(
            f"duplicated keys: {sorted(keys[keys.duplicated()].dropna().tolist())}"
        )
    out_of_range = keys[is_state & ~keys.between(low, high)]
    if not out_of_range.empty:
        problems.append(f"state keys outside {low}-{high}: {out_of_range.tolist()}")
    unassigned = keys[label == rows["unassigned_label"]].tolist()
    if unassigned != [cfg["unassigned_code"]]:
        problems.append(
            f"unassigned key is {unassigned}, expected {cfg['unassigned_code']}"
        )
    return CheckResult(
        "key", not problems, "; ".join(problems) or f"unique, states in {low}-{high}"
    )


def check_not_null(df: pd.DataFrame, rules: dict) -> CheckResult:
    label_col = rules["rows"]["label_column"]
    allowed = {
        (a["column"], a["row"]) for a in rules["rules"]["not_null"]["allow_null"]
    }
    found = [
        f"{col} @ {df.at[idx, label_col]}"
        for col in [c["name"] for c in rules["schema"]]
        for idx in df.index[df[col].isna()]
        if (col, df.at[idx, label_col]) not in allowed
    ]
    return CheckResult(
        "not_null", not found, "; ".join(found) or "nulls only where allowed"
    )


def check_non_negative(df: pd.DataFrame, rules: dict) -> CheckResult:
    numeric = columns_of_type(rules, "integer") + columns_of_type(rules, "ratio")
    values = df[numeric].apply(pd.to_numeric, errors="coerce")
    negatives = (values < 0).sum()
    bad = negatives[negatives > 0]
    return CheckResult(
        "non_negative",
        bad.empty,
        "; ".join(f"{c}: {n}" for c, n in bad.items()) or "no negatives",
    )


def check_control_total(df: pd.DataFrame, rules: dict) -> CheckResult:
    rows = rules["rows"]
    metrics = [
        c
        for c in columns_of_type(rules, "integer")
        if c != rules["rules"]["key"]["column"]
    ]
    values = df[metrics].apply(pd.to_numeric, errors="coerce")
    is_total = df[rows["label_column"]] == rows["total_label"]
    if is_total.sum() != 1:
        return CheckResult(
            "control_total", False, "cannot reconcile: total row missing or repeated"
        )
    diff = values[~is_total].sum() - values[is_total].iloc[0]
    bad = diff[diff.abs() > rules["rules"]["control_total"]["tolerance"]]
    detail = "; ".join(f"{c}: diff {d:,.0f}" for c, d in bad.items())
    return CheckResult(
        "control_total",
        bad.empty,
        detail or f"{len(metrics)} metrics reconcile with '{rows['total_label']}'",
    )


def check_derived(df: pd.DataFrame, rules: dict) -> CheckResult:
    problems = []
    for rule in rules["rules"]["derived"]:
        actual = pd.to_numeric(df[rule["column"]], errors="coerce")
        num = pd.to_numeric(df[rule["numerator"]], errors="coerce")
        den = pd.to_numeric(df[rule["denominator"]], errors="coerce")
        valid = den > 0
        diff = (actual[valid] - num[valid] / den[valid]).abs()
        over = int((diff > rule["tolerance"]).sum())
        if over:
            problems.append(f"{rule['column']}: {over} rows over tolerance")
    return CheckResult(
        "derived", not problems, "; ".join(problems) or "ratios match their formula"
    )


CHECKS = [
    check_schema,
    check_types,
    check_row_count,
    check_special_rows,
    check_key,
    check_not_null,
    check_non_negative,
    check_control_total,
    check_derived,
]


# --- Certification -----------------------------------------------------------


def run_checks(df: pd.DataFrame, rules: dict) -> list[CheckResult]:
    """Run every check. If the schema fails, the rest cannot run reliably."""
    results = [check_schema(df, rules)]
    if not results[0].passed:
        return results + [
            CheckResult(
                c.__name__.removeprefix("check_"), False, "skipped: schema failed"
            )
            for c in CHECKS[1:]
        ]
    return results + [check(df, rules) for check in CHECKS[1:]]


def to_typed(df: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Cast every column to the type declared in the schema."""
    typed = df.copy()
    for col in rules["schema"]:
        values = typed[col["name"]]
        if col["type"] != "text":
            values = pd.to_numeric(values, errors="coerce")
        typed[col["name"]] = values.astype(DTYPES[col["type"]])
    return typed


def write_report(path: Path, entry: dict, results: list[CheckResult]) -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Certification report: {path.name}",
        "",
        f"- **Status:** {entry['status']}",
        f"- **Period:** {entry['period']}",
        f"- **Run at (UTC):** {entry['run_at']}",
        f"- **SHA-256:** `{entry['sha256']}`",
        f"- **Rules version (SHA-256 of rules.yaml):** `{entry['rules_sha256'][:12]}`",
        "",
        "## Rules",
        "",
    ]
    lines += [
        f"- {'✅' if r.passed else '❌'} **{r.rule}**: {r.detail}" for r in results
    ]
    out = REPORT_DIR / f"{path.stem}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def certify(path: Path, rules: dict) -> dict:
    """Certify one workbook and return its audit entry."""
    entry = {
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "file": path.name,
        "period": None,
        "sha256": sha256(path),
        "rules_sha256": sha256(RULES_PATH),
        "source_url": None,
        "status": None,
        "failed_rules": [],
        "output": None,
    }

    already = [
        e
        for e in read_audit_log()
        if e["sha256"] == entry["sha256"] and e["status"] == "CERTIFIED"
    ]
    if already:
        entry.update(
            status="DUPLICATE",
            period=already[0]["period"],
            output=already[0]["output"],
            source_url=already[0]["source_url"],
        )
        return entry

    try:
        entry["period"] = parse_period(path, rules)
        entry["source_url"] = rules["source"]["url_pattern"].format(
            period=entry["period"]
        )
        df = extract(path, rules)
        results = run_checks(df, rules)
    # A certifier must never crash: any extraction error becomes a rejection.
    except Exception as exc:  # noqa: BLE001
        df = None
        results = [CheckResult("extraction", False, f"{type(exc).__name__}: {exc}")]

    entry["failed_rules"] = [r.rule for r in results if not r.passed]
    entry["status"] = "REJECTED" if entry["failed_rules"] else "CERTIFIED"

    if entry["status"] == "CERTIFIED":
        CERTIFIED_DIR.mkdir(parents=True, exist_ok=True)
        out = CERTIFIED_DIR / f"{rules['dataset']}_{entry['period']}.csv"
        to_typed(df, rules).to_csv(out, index=False)
    else:
        REJECTED_DIR.mkdir(parents=True, exist_ok=True)
        out = REJECTED_DIR / path.name
        shutil.copy2(path, out)
    entry["output"] = str(out)
    entry["report"] = str(write_report(path, entry, results))
    return entry


def append_audit(entry: dict) -> None:
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    rules = load_rules()
    files = [Path(arg) for arg in args] or sorted(RAW_DIR.glob("*.xlsx"))
    statuses = []
    for path in files:
        entry = certify(path, rules)
        append_audit(entry)
        statuses.append(entry["status"])
        failed = f" failed={entry['failed_rules']}" if entry["failed_rules"] else ""
        print(f"{entry['status']:<10} {path.name}{failed}")
    return 1 if "REJECTED" in statuses else 0


if __name__ == "__main__":
    sys.exit(main())
