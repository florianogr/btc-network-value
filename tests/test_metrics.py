"""Tests für Kennzahlen und Fair Values. Nummern in Klammern: Annahmen-Dokument."""

import runpy

import numpy as np
import pandas as pd
import pytest

from nvm import config, metrics

NVT_SIGNAL = 50.0
VELOCITY = 365 / NVT_SIGNAL
C = 2.5


@pytest.fixture
def synthetic() -> pd.DataFrame:
    """Volumen und Adressen sind konstant, MC schwankt symmetrisch (in Logs) um den Fair Value.

    MC / FV ist abwechselnd 2 und 1/2: Das geometrische Mittel trifft die Normalwerte genau,
    das arithmetische würde sie um den Faktor 1,25 verfehlen.
    """
    days = pd.date_range("2020-01-01", periods=800, freq="D", name="time")
    volume = pd.Series(1_000.0, index=days, name="TxVolUSD")
    fair = NVT_SIGNAL * 1_000.0
    addresses = pd.Series(np.sqrt(fair / C), index=days, name="AdrActCnt")
    factor = np.where(np.arange(800) % 2 == 0, 2.0, 0.5)
    df = pd.DataFrame({"TxVolUSD": volume, "CapMrktCurUSD": fair * factor})
    df["nvt"] = metrics.nvt(df["CapMrktCurUSD"], volume, 90)
    df["velocity_1y"] = metrics.velocity(df["CapMrktCurUSD"], volume, 365)
    df["metcalfe"] = metrics.metcalfe_value(addresses, 30)
    df["CapRealUSD"] = metrics.realized_cap(df["CapMrktCurUSD"], pd.Series(2.0, index=days))
    return df


def test_normal_values_known(synthetic):
    """Bekanntes NVT Signal, bekannte Velocity und bekanntes c kommen exakt heraus (F3)."""
    normal = metrics.normal_values(synthetic.iloc[-400:])
    assert normal["nvt"] == pytest.approx(NVT_SIGNAL, rel=1e-12)
    assert normal["velocity_1y"] == pytest.approx(VELOCITY, rel=1e-12)
    assert normal["c"] == pytest.approx(C, rel=1e-12)


def test_fair_values_known(synthetic):
    """Alle vier Fair Values treffen den bekannten Wert (K1, K3, K4, K5)."""
    normal = pd.Series({"nvt": NVT_SIGNAL, "velocity_1y": VELOCITY, "c": C})
    fv = metrics.fair_values(synthetic, normal).iloc[-400:]
    for col in ["fv_nvt", "fv_velocity", "fv_metcalfe"]:
        np.testing.assert_allclose(fv[col], NVT_SIGNAL * 1_000.0, rtol=1e-12)
    np.testing.assert_allclose(fv["fv_mvrv"], synthetic["CapMrktCurUSD"].iloc[-400:] / 2)


def test_metcalfe_averages_before_squaring():
    """Erst mitteln, dann quadrieren (F18): Mittel von 0 und 2 ist 1, quadriert 1 (nicht 2)."""
    addresses = pd.Series([0, 2, 0, 2], index=pd.date_range("2020-01-01", periods=4))
    result = metrics.metcalfe_value(addresses, window=2)
    assert np.isnan(result.iloc[0])
    assert result.iloc[1:].tolist() == [1.0, 1.0, 1.0]
    assert metrics.metcalfe_value(addresses, window=1).tolist() == [0.0, 4.0, 0.0, 4.0]


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan])
def test_geometric_mean_rejects_invalid(bad):
    with pytest.raises(ValueError):
        metrics.geometric_mean(pd.Series([1.0, bad]))


def test_missing_volume_day_is_skipped():
    """Ein fehlender Volumentag wird ausgelassen und zählt nicht als null."""
    days = pd.date_range("2020-01-01", periods=400, freq="D")
    volume = pd.Series(1_000.0, index=days, name="TxVolUSD")
    volume.iloc[-10] = np.nan
    cap = pd.Series(50_000.0, index=days)
    # Als null gezählt wäre das NVT Signal 50 x 90/89 und die Velocity 7,3 x 364/365.
    assert metrics.nvt(cap, volume, 90, 81).iloc[-1] == pytest.approx(50.0, rel=1e-12)
    assert metrics.velocity(cap, volume, 365, 330).iloc[-1] == pytest.approx(7.3, rel=1e-12)

    panel = pd.DataFrame({"TxVolUSD": volume, "metcalfe": 1.0, "CapRealUSD": 1.0})
    normal = pd.Series({"nvt": 50.0, "velocity_1y": 7.3, "c": 1.0})
    fv = metrics.fair_values(panel, normal, 90, 81, 365, 330).iloc[-1]
    assert fv["fv_nvt"] == pytest.approx(50_000.0, rel=1e-12)
    assert fv["fv_velocity"] == pytest.approx(50_000.0, rel=1e-12)


@pytest.fixture(scope="module")
def built():
    """Panels frisch aus den Rohdaten, ohne Dateien zu schreiben."""
    return runpy.run_path(str(config.ROOT / "scripts" / "02_build_panel.py"))["build"]()


@pytest.mark.parametrize("col", ["fv_nvt", "fv_velocity", "fv_metcalfe", *config.COMPARISONS])
def test_mean_log_deviation_is_zero(built, col):
    """Im Monatspanel ist der Mittelwert von ln(MC / FV) null (F3)."""
    monthly = built.monthly
    assert len(monthly) == 177
    assert np.log(monthly["CapMrktCurUSD"] / monthly[col]).mean() == pytest.approx(0, abs=1e-10)


def test_both_panels_use_same_constants(built):
    """An den Monatsenden stimmen Tages- und Monatspanel überein."""
    daily, monthly = built.daily, built.monthly
    cols = ["fv_nvt", "fv_velocity", "fv_metcalfe", "fv_mvrv"]
    pd.testing.assert_frame_equal(daily.loc[monthly.index, cols], monthly[cols], check_freq=False)


def test_btc_volume_removes_price():
    """Konstantes Volumen in BTC bei steigendem Preis: Die Reihe in BTC ist konstant (F8)."""
    days = pd.date_range("2020-01-01", periods=400, freq="D")
    price = pd.Series(np.linspace(100, 900, 400), index=days)
    panel = pd.DataFrame({"PriceUSD": price, "TxVolUSD": 7 * price, "CapMrktCurUSD": price})
    panel.loc[days[-10], "TxVolUSD"] = np.nan
    last = metrics.comparison_series(panel, 365, 330, 90, 81, 365, 330).iloc[-1]
    assert last["fv_nvt_btc"] == pytest.approx(7)
    assert last["fv_velocity_btc"] == pytest.approx(7 * 365)
    assert last["fv_placebo"] == pytest.approx(price.iloc[-365:].mean())
