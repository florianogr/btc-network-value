"""Tests für Fit und Kointegration (T1, T2, F23)."""

import numpy as np
import pandas as pd
import pytest

from nvm import config, econometrics, metrics

MONTHS = pd.date_range(config.SAMPLE_START, config.SAMPLE_END, freq="ME", name="time")


PAIRS = 40  # ein einzelnes Paar kann zufällig falsch ausfallen, deshalb Quoten über viele Paare


def random_walk(seed: int) -> pd.Series:
    steps = np.random.default_rng(seed).normal(0.02, 0.2, len(MONTHS))
    return pd.Series(np.cumsum(steps), index=MONTHS)


def noise(seed: int) -> pd.Series:
    """Stationäre AR(1)-Abweichung mit Persistenz 0,5."""
    rng = np.random.default_rng(seed)
    return pd.Series(econometrics.simulate_ar1(0.5, 0.2, len(MONTHS), 1, rng)[0], index=MONTHS)


def results(make_pair, criterion: str) -> list[dict]:
    """Testergebnisse für PAIRS Paare (ln MC, ln FV) mit festen, verschiedenen Seeds."""
    return [
        econometrics.cointegration_tests(
            *make_pair(3 * i), config.MAX_LAGS, criterion, config.SIGNIFICANCE
        )
        for i in range(PAIRS)
    ]


def pass_rate(res: list[dict]) -> float:
    return np.mean([r["n_passed"] >= config.MIN_TESTS_PASSED for r in res])


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_cointegrated_pairs_pass(criterion):
    res = results(lambda s: (random_walk(s) + noise(s + 1), random_walk(s)), criterion)
    assert pass_rate(res) >= 0.95
    assert np.median([r["beta"] for r in res]) == pytest.approx(1.0, abs=0.05)


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_independent_random_walks_fail(criterion):
    res = results(lambda s: (random_walk(s), random_walk(s + 2)), criterion)
    assert pass_rate(res) <= 0.10


@pytest.mark.parametrize("criterion", ["aic", "bic"])
def test_negative_relation_fails(criterion):
    """Kointegriert mit beta = -1: Johansen findet meist eine Beziehung, sie zählt nie (F23)."""
    res = results(lambda s: (-random_walk(s) + noise(s + 1), random_walk(s)), criterion)
    assert np.mean([r["trace0"] > r["crit0"] for r in res]) >= 0.95
    assert np.median([r["beta"] for r in res]) == pytest.approx(-1.0, abs=0.05)
    assert not any(r["passed"]["johansen"] or r["passed"]["engle_granger"] for r in res)
    assert pass_rate(res) == 0


def test_r2_is_one_for_perfect_fair_value():
    mc = np.exp(random_walk(1))
    fit = metrics.fit_statistics(mc, mc)
    assert (fit["r2"], fit["r2_change"]) == (1.0, 1.0)
    assert (fit["rmse"], fit["rmse_change"]) == (0.0, 0.0)


def test_r2_negative_if_worse_than_mean():
    """Der Mittelwert selbst ergibt genau null, ein verschobener Mittelwert ist schlechter."""
    mc = np.exp(random_walk(1))
    mean = pd.Series(np.exp(np.log(mc).mean()), index=MONTHS)
    assert metrics.fit_statistics(mc, mean)["r2"] == pytest.approx(0.0, abs=1e-12)
    assert metrics.fit_statistics(mc, mean * 5)["r2"] < 0
