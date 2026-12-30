"""Tests zur Ergebnistabelle (T6, F30)."""

import itertools

import pytest

from nvm import config, econometrics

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
    names = list(config.RESULT_SERIES.values())
    assert [name for name in results if name] == names
    for name in names:
        r2, r2_change, tests, direction, oos, p, explains, tracks, predicts = results[name]
        assert [r2, r2_change] == [fit[name][0], fit[name][2]]
        if name == "Stock-to-Flow":
            assert {tests, direction, oos, p, explains, tracks, predicts} == {"--"}
            continue
        assert tests == f"{cointegration[name][-2]}/3"
        assert direction == dynamics[name][-2]
        assert [oos, p] == prediction[name][2:4]
        assert explains == ("yes" if int(tests[0]) >= config.MIN_TESTS_PASSED else "no")
        assert tracks == ("yes" if direction == "metric follows MC" else "no")
        assert predicts == prediction[name][-1]
