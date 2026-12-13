"""Certification tests: one valid load and one deliberate failure per rule family."""

import json
from pathlib import Path

from data_ingestion_certification.certify import AUDIT_LOG, certify
from data_ingestion_certification.extract import load_rules

BANKING = "Banca múltiple"
BRANCHES = "Sucursales\nNúmero"


def test_valid_workbook_is_certified(make_workbook):
    entry = certify(make_workbook(), load_rules())
    assert entry["status"] == "CERTIFIED", entry["failed_rules"]
    assert Path(entry["output"]).exists()


def test_same_file_twice_is_duplicate(make_workbook):
    path = make_workbook()
    rules = load_rules()
    first = certify(path, rules)
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_LOG.write_text(json.dumps(first) + "\n", encoding="utf-8")
    second = certify(path, rules)
    assert second["status"] == "DUPLICATE"
    assert second["source_url"] == first["source_url"]




def test_detail_not_matching_total_is_rejected(make_workbook):
    def add_branches(grid, layout):
        grid.iat[layout.row("Estado 1"), layout.col(BANKING, BRANCHES)] += 5

    entry = certify(make_workbook(mutate=add_branches), load_rules())
    assert entry["status"] == "REJECTED"
    assert entry["failed_rules"] == ["control_total"]
    assert Path(entry["output"]).parent.name == "rejected"


def test_text_in_numeric_column_is_rejected(make_workbook):
    def put_text(grid, layout):
        grid.iat[layout.row("Estado 2"), layout.col(BANKING, BRANCHES)] = "n.d."

    entry = certify(make_workbook(mutate=put_text), load_rules())
    assert "types" in entry["failed_rules"]


def test_renamed_column_fails_schema(make_workbook):
    def rename(grid, layout):
        grid.iat[11, layout.col(BANKING, BRANCHES)] = "Branches"

    entry = certify(make_workbook(mutate=rename), load_rules())
    assert entry["failed_rules"][0] == "schema"


def test_duplicated_key_is_rejected(make_workbook):
    def duplicate_key(grid, layout):
        grid.iat[layout.row("Estado 2"), 2] = 1

    entry = certify(make_workbook(mutate=duplicate_key), load_rules())
    assert "key" in entry["failed_rules"]


def test_unexpected_file_name_is_rejected(make_workbook):
    entry = certify(make_workbook(name="cnbv_march.xlsx"), load_rules())
    assert entry["failed_rules"] == ["extraction"]
