"""Tests zur Ergebnistabelle (T6, F30)."""

import itertools

import pandas as pd
import pytest

from nvm import config, data, econometrics

DIRECTIONS = ["metric follows MC", "MC follows metric", "both", "none"]


def read_table(name: str) -> dict[str, list[str]]:
    """Zeilen einer Tabelle aus output/tables, Zeilenname -> Zellen."""
    rows = {}
    for line in (config.TABLES_DIR / f"{name}.tex").read_text(encoding="utf-8").splitlines():
        if line.endswith(r"\\") and "&" in line:
            first, *cells = (cell.strip() for cell in line.removesuffix(r"\\").split("&"))
            rows[first] = cells
    return rows


@pytest.mark.parametrize(
    ("passed", "direction", "predicts"),
    list(itertools.product(range(4), DIRECTIONS, [True, False])),
)
def test_classification(passed, direction, predicts):
    result = econometrics.classify(passed, config.MIN_TESTS_PASSED, direction, predicts)
    assert result == {
        "Explains": passed in (2, 3),
        "Tracks": direction == "metric follows MC",
        "Predicts": predicts,
    }


def test_results_match_single_tables():
    results, fit, cointegration, dynamics, prediction = (
        read_table(name) for name in ("results", "fit", "cointegration", "dynamics", "prediction")
    )
    assert [name for name in results if name] == list(config.RESULT_SERIES.values())
    for col, short_name in config.RESULT_SERIES.items():
        name = (config.METHODS | config.COMPARISONS)[col]  # Name in den Einzeltabellen
        r2, r2_change, tests, oos, p, explains, tracks, predicts = results[short_name]
        assert [r2, r2_change] == [fit[name][0], fit[name][2]]
        if name == "Stock-to-Flow":
            assert {tests, oos, p, explains, tracks, predicts} == {"--"}
            continue
        assert tests == f"{cointegration[name][-2]}/3"
        assert [oos, p] == prediction[name][2:4]
        assert explains == ("yes" if int(tests[0]) >= config.MIN_TESTS_PASSED else "no")
        assert tracks == ("yes" if dynamics[name][-2] == "metric follows MC" else "no")
        assert predicts == prediction[name][-1]


def test_excel_file_matches_panel():
    """checks/panel_monthly.csv: Spalten in fester Reihenfolge, deutsches Zahlenformat."""
    csv = pd.read_csv(
        config.CHECKS_DIR / "panel_monthly.csv", sep=";", decimal=",", index_col="date"
    )
    assert list(csv) == ["CapMrktCurUSD", *config.METHODS, *config.COMPARISONS]
    assert len(csv) == 177
    panel = data.load_panel("monthly")[list(csv)]
    assert csv.to_numpy() == pytest.approx(panel.to_numpy(), rel=1e-12)
