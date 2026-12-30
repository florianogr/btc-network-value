"""Tests zu den Prognosen (T4, F6, F28, F29)."""

import runpy

import numpy as np
import pandas as pd
import pytest

from nvm import config, econometrics, metrics

# Ein Jahr Vorlauf für das Momentum, wie im Panel
MONTHS = pd.date_range("2011-01-01", config.SAMPLE_END, freq="ME", name="time")
SAMPLE = MONTHS[MONTHS >= config.SAMPLE_START]
FIRST_ORIGIN = econometrics.first_origin(SAMPLE, config.OOS_START)
PAIRS = 200


def make_pair(seed: int, catch_up: float) -> tuple[pd.Series, pd.Series]:
    """ln MC und ln FV. MC wächst um 2 % im Monat und holt `catch_up` der Abweichung auf.

    Bei catch_up = 0 sind beide unabhängige Random Walks mit gleichbleibendem Wachstum.
    """
    rng = np.random.default_rng(seed)
    fv = np.cumsum(rng.normal(0.02, 0.2, len(MONTHS)))
    shocks = rng.normal(0.02, 0.2, len(MONTHS))
    mc = np.zeros(len(MONTHS))
    for t in range(1, len(MONTHS)):
        mc[t] = mc[t - 1] - catch_up * (mc[t - 1] - fv[t - 1]) + shocks[t]
    return pd.Series(mc, index=MONTHS), pd.Series(fv, index=MONTHS)


def inputs(ln_mc: pd.Series, ln_fv: pd.Series) -> tuple[pd.Series, pd.DataFrame]:
    """ln MC der Stichprobe und die Regressoren Momentum und ln(MC/FV)."""
    momentum = metrics.momentum(np.exp(ln_mc), config.MOMENTUM_MONTHS)
    x = pd.DataFrame({"momentum": momentum, "metric": ln_mc - ln_fv})
    return ln_mc.loc[SAMPLE], x.loc[SAMPLE]


def pass_rate(catch_up: float) -> float:
    passed = []
    for seed in range(PAIRS):
        ln_mc, x = inputs(*make_pair(seed, catch_up))
        comparisons = [
            econometrics.compare_forecasts(ln_mc, benchmark, x["metric"], 1, FIRST_ORIGIN)
            for benchmark in (x[[]], x[["momentum"]])
        ]
        passed.append(econometrics.prediction_passed(comparisons, config.SIGNIFICANCE))
    return np.mean(passed)


@pytest.mark.parametrize("horizon", config.FORECAST_HORIZONS)
def test_no_look_ahead(horizon):
    """Andere Werte nach Monat t ändern die Prognosen bis t nicht, danach schon."""
    t = pd.Timestamp("2023-06-30")
    ln_mc, ln_fv = make_pair(1, 0.2)
    later = MONTHS > t
    noise = np.random.default_rng(2).normal(0, 5, (2, len(MONTHS))) * later
    original = econometrics.expanding_forecasts(*inputs(ln_mc, ln_fv), horizon, FIRST_ORIGIN)
    changed = econometrics.expanding_forecasts(
        *inputs(ln_mc + noise[0], ln_fv + noise[1]), horizon, FIRST_ORIGIN
    )
    pd.testing.assert_series_equal(original.loc[:t], changed.loc[:t], check_exact=True)
    assert not np.allclose(original.loc[original.index > t], changed.loc[changed.index > t])


@pytest.mark.parametrize("horizon", config.FORECAST_HORIZONS)
def test_scale_of_fair_value_does_not_matter(horizon):
    """FV mal Konstante: gleiche Prognosen, der Normalwert bringt kein Vorwissen hinein (F6)."""
    ln_mc, ln_fv = make_pair(1, 0.2)
    original = econometrics.expanding_forecasts(*inputs(ln_mc, ln_fv), horizon, FIRST_ORIGIN)
    scaled = econometrics.expanding_forecasts(
        *inputs(ln_mc, ln_fv + np.log(50)), horizon, FIRST_ORIGIN
    )
    np.testing.assert_allclose(scaled, original, rtol=0, atol=1e-10)


@pytest.mark.parametrize(("horizon", "n"), [(1, 81), (3, 79), (6, 76), (12, 70)])
def test_number_of_forecasts_and_target_months(horizon, n):
    ln_mc, x = inputs(*make_pair(1, 0.2))
    res = econometrics.compare_forecasts(ln_mc, x[[]], x["metric"], horizon, FIRST_ORIGIN)
    assert res["n"] == n
    assert res["errors"].index[-1] == config.SAMPLE_END


def test_benchmark_is_historical_mean():
    """Ohne Regressor ist der Fehler die Veränderung minus Mittel der bis dahin bekannten."""
    ln_mc, x = inputs(*make_pair(1, 0.2))
    res = econometrics.compare_forecasts(ln_mc, x[[]], x["metric"], 1, FIRST_ORIGIN)
    change = ln_mc.diff()
    expected = (change - change.expanding().mean().shift(1)).loc[res["errors"].index]
    np.testing.assert_allclose(res["errors"]["without"], expected)


def test_catching_up_market_passes():
    assert pass_rate(0.2) >= 0.90


def test_unrelated_metric_rarely_passes():
    assert pass_rate(0.0) <= 0.15


@pytest.mark.parametrize("horizon", config.FORECAST_HORIZONS)
def test_batch_matches_single_series(horizon):
    """Die vektorisierte Rechnung der Kontrollrechnung ergibt dasselbe wie die einzelne."""
    pairs = [make_pair(seed, catch_up) for seed in range(20) for catch_up in (0.0, 0.05)]
    single = []
    for mc, fv in pairs:
        ln_mc, x = inputs(mc, fv)
        comparisons = [
            econometrics.compare_forecasts(ln_mc, b, x["metric"], horizon, FIRST_ORIGIN)
            for b in (x[[]], x[["momentum"]])
        ]
        single.append(econometrics.prediction_passed(comparisons, config.SIGNIFICANCE))
    batch = econometrics.batch_prediction_passed(
        np.array([mc for mc, _ in pairs]),
        np.array([fv.loc[SAMPLE] for _, fv in pairs]),
        config.MOMENTUM_MONTHS,
        horizon,
        SAMPLE.get_loc(FIRST_ORIGIN),
        config.SIGNIFICANCE,
    )
    assert 0 < sum(single) < len(single)
    assert batch.tolist() == single

    ln_mc, x = inputs(*pairs[1])
    y = (ln_mc.shift(-horizon) - ln_mc).fillna(0).to_numpy()[None]
    design = np.column_stack([np.ones(len(x)), x])[None]
    batch_values = econometrics.batch_forecasts(y, design, horizon, SAMPLE.get_loc(FIRST_ORIGIN))
    expected = econometrics.expanding_forecasts(ln_mc, x, horizon, FIRST_ORIGIN)[:-horizon]
    np.testing.assert_allclose(batch_values[0], expected, atol=1e-8)


def test_simulated_series_keep_2011_and_growth():
    months = MONTHS[11:]
    ln_mc = make_pair(1, 0.0)[0]
    growth = pd.DataFrame({"g": 0.01}, index=months[1:])["g"]
    paths = econometrics.simulate_ln_mc(ln_mc, growth, 50, seed=1)
    assert paths.shape == (50, len(MONTHS))
    assert (paths[:, :12] == ln_mc.iloc[:12].to_numpy()).all()
    size = np.abs(np.diff(paths[:, 11:], axis=1) - 0.01)
    expected = np.abs(ln_mc.diff().iloc[12:].to_numpy() - 0.01)
    np.testing.assert_allclose(size, np.tile(expected, (50, 1)))


def test_slowing_growth_causes_false_alarms():
    """Bei nachlassendem Wachstum besteht T4 oft auch ohne Bezug zur MC (F29)."""
    script = runpy.run_path(str(config.ROOT / "scripts" / "04_prediction.py"))
    share = script["false_alarms"](200, ["fv_nvt"], (1,))["1 month"]
    assert share["Constant", "NVT"] <= 20
    assert share["Slowing", "NVT"] > 25
