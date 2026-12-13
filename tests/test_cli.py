"""The single entry point runs the automated flow end to end."""

from pathlib import Path

from data_ingestion_certification.cli import main

BRANCHES = ("Banca múltiple", "Sucursales\nNúmero")


def open_five_branches(grid, layout):
    """A new quarter: 5 more branches in Estado 1, and the national total agrees."""
    column = layout.col(*BRANCHES)
    for label in ("Estado 1", "Nacional"):
        grid.iat[layout.row(label), column] += 5


def test_run_profiles_and_certifies(make_workbook):
    make_workbook("202512")
    make_workbook("202603", mutate=open_five_branches)  # different bytes, no DUPLICATE
    assert main(["run"]) == 0
    assert len(list(Path("reports/profiling").glob("*.md"))) == 2
    assert len(list(Path("data/certified").glob("*.csv"))) == 2


def test_run_returns_1_when_a_load_is_rejected(make_workbook):
    def break_total(grid, layout):
        grid.iat[
            layout.row("Nacional"), layout.col("Banca múltiple", "TPV\nNúmero")
        ] = 0

    make_workbook(mutate=break_total)
    assert main(["run"]) == 1
