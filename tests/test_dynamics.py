"""Tests zu Kriterium 3: Granger-Test nach Toda-Yamamoto, VECM und Bounds-Test (F25, F26, F27)."""

import numpy as np
import pandas as pd
import pytest

from nvm import config, econometrics

MONTHS = pd.date_range(config.SAMPLE_START, config.SAMPLE_END, freq="ME", name="time")
PAIRS = 100
DRAWS = 999  # weniger Ziehungen als in der Arbeit, damit die Tests schnell bleiben


def leader_and_follower(seed: int) -> tuple[pd.Series, pd.Series]:
    """Random Walk und eine Reihe, die jeden Monat 30 % des Abstands vom Vormonat aufholt."""
    rng = np.random.default_rng(seed)
    leader = np.cumsum(rng.normal(0.02, 0.2, len(MONTHS)))
    shocks = rng.normal(0.0, 0.1, len(MONTHS))
    follower = np.zeros(len(MONTHS))
    for t in range(1, len(MONTHS)):
        gap = leader[t - 1] - follower[t - 1]
        follower[t] = follower[t - 1] + 0.3 * gap + shocks[t]
    return pd.Series(leader, index=MONTHS), pd.Series(follower, index=MONTHS)


def granger(ln_mc: pd.Series, ln_fv: pd.Series) -> dict:
    return econometrics.toda_yamamoto(
        ln_mc, ln_fv, config.MAX_LAGS, config.EXTRA_LAGS, DRAWS, seed=1
    )


def test_result_names_the_follower():
    """Vertauschte Reihen drehen das Ergebnis um. Mehr als rund 95 % sind nicht möglich, weil
    die Gegenrichtung auf dem 5-%-Niveau zufällig anschlägt."""
    pairs = [leader_and_follower(s) for s in range(PAIRS)]
    forward = [granger(leader, follower)["result"] for leader, follower in pairs]
    swapped = [granger(follower, leader)["result"] for leader, follower in pairs]
    assert np.mean([r == "metric follows MC" for r in forward]) >= 0.85
    assert np.mean([r == "MC follows metric" for r in swapped]) >= 0.85


def test_no_false_alarm_with_changing_volatility():
    """Unabhängige Random Walks, in der ersten Hälfte dreimal so starke Schwankung."""
    scale = np.where(np.arange(len(MONTHS)) < len(MONTHS) // 2, 0.3, 0.1)
    p_values = []
    for seed in range(200):
        steps = np.random.default_rng(seed).normal(0.0, 1.0, (2, len(MONTHS))) * scale
        mc, fv = (pd.Series(np.cumsum(s), index=MONTHS) for s in steps)
        res = granger(mc, fv)
        p_values.append([res["mc_to_fv"]["p"], res["fv_to_mc"]["p"]])
    rates = (np.array(p_values) < config.SIGNIFICANCE).mean(axis=0)
    assert rates.max() <= 0.10


def test_vecm_follower_adjusts():
    """Folgt die Kennzahl der MC, korrigiert sie die Abweichung und nicht der Markt."""
    fv_adjusts, mc_adjusts, betas = [], [], []
    for seed in range(PAIRS):
        mc, fv = leader_and_follower(seed)
        beta = econometrics.vecm_beta(mc, fv, lags=1)
        alpha = econometrics.adjustment(mc, fv, beta, 1, DRAWS, seed=1)
        fv_adjusts.append(alpha["fv"]["alpha"] > 0 and alpha["fv"]["p"] < config.SIGNIFICANCE)
        mc_adjusts.append(alpha["mc"]["alpha"] < 0 and alpha["mc"]["p"] < config.SIGNIFICANCE)
        betas.append(beta)
    assert np.mean(fv_adjusts) >= 0.95
    assert np.mean(mc_adjusts) <= 0.10
    assert np.median(betas) == pytest.approx(1.0, abs=0.05)


def test_adjustment_matches_vecm():
    """Mit dem Beta des VECM ergibt OLS dieselben alpha wie statsmodels.

    statsmodels teilt die Varianz durch n statt n - k, deshalb sind die t-Werte dort größer.
    """
    mc, fv = leader_and_follower(1)
    res = econometrics.fit_vecm(pd.DataFrame({"mc": mc, "fv": fv}), k_ar_diff=2)
    alpha = econometrics.adjustment(mc, fv, econometrics.vecm_beta(mc, fv, 2), 2, DRAWS, seed=1)
    assert [alpha["mc"]["alpha"], alpha["fv"]["alpha"]] == pytest.approx(res.alpha[:, 0])
    n, k = res.nobs, 6  # Konstante, Abweichung und zwei Lags von zwei Reihen
    f_values = res.tvalues_alpha[:, 0] ** 2 * (n - k) / n
    assert [alpha["mc"]["f"], alpha["fv"]["f"]] == pytest.approx(f_values)


def test_bounds_test_detects_relation():
    """ln MC folgt ln FV: meist "yes". Unabhängige Random Walks: selten "yes"."""

    def rate(make_pair) -> float:
        res = [
            econometrics.bounds_test(
                *make_pair(s), config.MAX_LAGS, config.BOUNDS_LOWER, config.BOUNDS_UPPER
            )["result"]
            for s in range(PAIRS)
        ]
        return np.mean([r == "yes" for r in res])

    assert rate(lambda s: leader_and_follower(s)[::-1]) >= 0.95
    assert rate(lambda s: (leader_and_follower(s)[0], leader_and_follower(s + PAIRS)[0])) <= 0.15
