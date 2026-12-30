"""Tests für Stock-to-Flow nach PlanB (F11, F19)."""

import runpy

import numpy as np
import pandas as pd
import pytest

from nvm import config, econometrics, metrics

A, B = 14.0, 3.0


@pytest.fixture
def synthetic() -> pd.DataFrame:
    """Monatswerte 07/2010 bis 09/2026 mit exakt ln(MC) = A + B ln(SF)."""
    months = pd.date_range(config.S2F_START, config.SAMPLE_END, freq="ME", name="time")
    sf = pd.Series(np.linspace(1, 100, len(months)), index=months)
    return pd.DataFrame({"sf": sf, "mc": np.exp(A) * sf**B})


def fit(df: pd.DataFrame):
    return econometrics.fit_s2f(df["mc"], df["sf"], config.S2F_FIT_END, config.S2F_HAC_LAGS)


def test_fit_recovers_known_parameters(synthetic):
    res = fit(synthetic)
    assert res.nobs == 104
    assert res.params["a"] == pytest.approx(A, rel=1e-9)
    assert res.params["b"] == pytest.approx(B, rel=1e-9)
    fv = metrics.s2f_fair_value(synthetic["sf"], res.params["a"], res.params["b"])
    np.testing.assert_allclose(fv, synthetic["mc"], rtol=1e-8)


def test_values_after_fit_end_do_not_matter(synthetic):
    """Andere Werte nach 02/2019 ändern a und b nicht, andere Werte im Februar 2019 schon."""
    base = fit(synthetic).params
    after = synthetic.copy()
    after.loc[after.index > config.S2F_FIT_END] *= 7.0
    pd.testing.assert_series_equal(fit(after).params, base, check_exact=True)

    last = synthetic.copy()
    last.loc[config.S2F_FIT_END, "mc"] *= 7.0
    assert fit(last).params["b"] != pytest.approx(base["b"], rel=1e-6)


def test_sf_planb_by_hand():
    """(2.200.000 - 1.000.000) / (25.000 x 12) = 4 und (2.500.000 - 1.000.000) / (300.000) = 5."""
    supply = pd.Series([2_200_000.0, 2_500_000.0])
    issuance = pd.Series([25_000.0, 25_000.0])
    assert metrics.stock_to_flow_planb(supply, issuance, 1_000_000).tolist() == [4.0, 5.0]


def test_s2f_panel():
    """195 Monate, Zufluss ist die Monatssumme, Fair Value steht gleich im Monatspanel."""
    built = runpy.run_path(str(config.ROOT / "scripts" / "02_build_panel.py"))["build"]()
    s2f, monthly = built.s2f, built.monthly
    assert len(s2f) == 195
    assert (s2f.index[0], s2f.index[-1]) == (pd.Timestamp("2010-07-31"), config.SAMPLE_END)
    # Juli 2010: Rohdaten von Hand summiert ergeben 393.750 BTC, Bestand 3.572.050 BTC
    assert s2f["IssMonthNtv"].iloc[0] == pytest.approx(393_750)
    assert s2f["sf_planb"].iloc[0] == pytest.approx(2_572_050 / (393_750 * 12))
    np.testing.assert_allclose(monthly["fv_s2f"], s2f.loc[monthly.index, "fv_s2f"])
