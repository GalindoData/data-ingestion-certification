"""Shared pytest fixtures: a synthetic CNBV workbook with the real layout.

The numbers are invented; only the structure mirrors the published files
(two empty columns, sector labels on row 9, metric names on row 11,
32 states + 'No identificado' + 'Nacional').
"""

import shutil
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SHEET = "BD Infraestructura Edo"
SECTOR_ROW, HEADER_ROW, N_COLUMNS = 9, 11, 47

GENERAL = [
    "Clave Estado",
    "Región",
    "Estado",
    "Número de municipios",
    "Población total",
    "Población adulta",
    "Población adulta Mujeres",
    "Población adulta Hombres",
    "% Población adulta",
]
METRICS = [
    f"{name}\nNúmero"
    for name in [
        "Sucursales",
        "Cajeros automáticos",
        "TPV",
        "Establecimientos con TPV",
        "Cuentas que efectúan transacciones por celular",
        "Transacciones en cajeros automáticos",
        "Transacciones en TPV",
    ]
]
BLOCKS = [
    ("Información general", GENERAL),
    ("Todos los sectores", ["Extra metric\nNúmero", *METRICS]),
    ("Banca múltiple", METRICS),
    ("Banca de desarrollo", METRICS),
    ("Sociedades Cooperativas de Ahorro y Préstamo", METRICS),
    ("Sociedades Financieras Populares", METRICS),
]


class Layout:
    """Maps (block, header) and row labels to grid positions."""

    def __init__(self) -> None:
        self.columns: dict[tuple[str, str], int] = {}
        position = 2
        for block, headers in BLOCKS:
            for header in headers:
                self.columns[(block, header)] = position
                position += 1
        self.rows = {f"Estado {i}": HEADER_ROW + i for i in range(1, 33)}
        self.rows["No identificado"] = HEADER_ROW + 33
        self.rows["Nacional"] = HEADER_ROW + 34

    def col(self, block: str, header: str) -> int:
        return self.columns[(block, header)]

    def row(self, label: str) -> int:
        return self.rows[label]


def build_grid(layout: Layout) -> pd.DataFrame:
    """A valid 46 x 47 sheet, with totals that reconcile."""
    grid = pd.DataFrame(
        [[None] * N_COLUMNS for _ in range(HEADER_ROW + 35)], dtype=object
    )
    for block, headers in BLOCKS:
        grid.iat[SECTOR_ROW, layout.col(block, headers[0])] = block
        for header in headers:
            grid.iat[HEADER_ROW, layout.col(block, header)] = header

    numeric_cols = [
        c
        for (b, h), c in layout.columns.items()
        if (b, h)
        not in {
            ("Información general", "Clave Estado"),
            ("Información general", "Región"),
            ("Información general", "Estado"),
            ("Información general", "% Población adulta"),
        }
    ]
    general = dict(
        zip(GENERAL, [layout.col("Información general", h) for h in GENERAL])
    )

    for i in range(1, 33):
        r = layout.row(f"Estado {i}")
        for c in numeric_cols:
            grid.iat[r, c] = 10 * i + c
        grid.iat[r, general["Clave Estado"]] = i
        grid.iat[r, general["Región"]] = f"Región {1 + i % 6}"
        grid.iat[r, general["Estado"]] = f"Estado {i}"
        grid.iat[r, general["Población total"]] = 1000 * i
        grid.iat[r, general["Población adulta"]] = 750 * i
        grid.iat[r, general["% Población adulta"]] = 0.75

    r = layout.row("No identificado")
    for c in numeric_cols:
        grid.iat[r, c] = 1
    grid.iat[r, general["Clave Estado"]] = 99
    grid.iat[r, general["Región"]] = "No aplica"
    grid.iat[r, general["Estado"]] = "No identificado"
    grid.iat[r, general["Población total"]] = 0
    grid.iat[r, general["Población adulta"]] = 0
    grid.iat[r, general["% Población adulta"]] = "No aplica"

    r = layout.row("Nacional")
    detail = grid.iloc[HEADER_ROW + 1 : r]
    for c in numeric_cols:
        grid.iat[r, c] = int(pd.to_numeric(detail[c]).sum())
    grid.iat[r, general["Estado"]] = "Nacional"
    total = grid.iat[r, general["Población total"]]
    grid.iat[r, general["% Población adulta"]] = (
        grid.iat[r, general["Población adulta"]] / total
    )
    return grid


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An isolated project folder with the real rules.yaml and an empty data/raw/."""
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "rules.yaml", tmp_path / "config" / "rules.yaml")
    (tmp_path / "data" / "raw").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def make_workbook(workspace: Path):
    """Factory: write a workbook to data/raw/, optionally altered by `mutate(grid, layout)`."""

    def _make(period: str = "202603", mutate=None, name: str | None = None) -> Path:
        layout = Layout()
        grid = build_grid(layout)
        if mutate is not None:
            mutate(grid, layout)
        path = (
            workspace
            / "data"
            / "raw"
            / (name or f"Base_de_Datos_de_Inclusion_Financiera_{period}.xlsx")
        )
        grid.to_excel(path, sheet_name=SHEET, header=False, index=False)
        return path

    return _make
