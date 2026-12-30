"""Ökonometrische Bausteine: Einheitswurzeltests, Kointegration, VECM, Granger, OOS-R², S2F."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tsa.stattools import adfuller, grangercausalitytests, kpss
from statsmodels.tsa.vector_ar.vecm import VECM, coint_johansen


def unit_root_table(df: pd.DataFrame) -> pd.DataFrame:
    """ADF (H0: Einheitswurzel) und KPSS (H0: Stationarität) für jede Spalte."""
    rows = {}
    for col in df.columns:
        x = df[col].dropna()
        adf_stat, adf_p, *_ = adfuller(x, autolag="AIC", result_object=False)
        kpss_stat, kpss_p, *_ = kpss(x, regression="c", nlags="auto", result_object=False)
        rows[col] = {
            "ADF": adf_stat,
            "ADF p": adf_p,
            "KPSS": kpss_stat,
            "KPSS p": kpss_p,
        }
    return pd.DataFrame(rows).T


def johansen(df: pd.DataFrame, det_order: int = 0, k_ar_diff: int = 1) -> pd.DataFrame:
    """Johansen-Trace-Test mit 5 %-kritischen Werten."""
    res = coint_johansen(df.dropna(), det_order, k_ar_diff)
    return pd.DataFrame(
        {"Trace": res.lr1, "5% crit.": res.cvt[:, 1]},
        index=[f"r <= {i}" for i in range(len(res.lr1))],
    )


def fit_log_mc(market_cap: pd.Series, x: pd.Series, end: pd.Timestamp, hac_lags: int):
    """OLS ln(MC) = a + b x mit Newey-West-Standardfehlern, Monate bis einschließlich `end`."""
    df = pd.DataFrame({"mc": market_cap, "x": x}).loc[:end]
    exog = pd.DataFrame({"a": 1.0, "b": df["x"]})
    return sm.OLS(np.log(df["mc"]), exog).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})


def fit_s2f(market_cap: pd.Series, sf: pd.Series, end: pd.Timestamp, hac_lags: int):
    """OLS ln(MC) = a + b ln(SF) mit Newey-West-Standardfehlern (F19).

    Nutzt nur Monate bis einschließlich `end`. Parameter im Ergebnis: "a" und "b".
    """
    return fit_log_mc(market_cap, np.log(sf), end, hac_lags)


def fit_quality(
    market_cap: pd.Series, x: pd.Series, end: pd.Timestamp, hac_lags: int
) -> dict[str, float]:
    """Güte von ln(MC) = a + b x bis `end` und danach mit festen a und b (F20).

    Die Abweichung ist ln(MC/FV) = ln(MC) - a - b x.
    """
    res = fit_log_mc(market_cap, x, end, hac_lags)
    deviation = np.log(market_cap) - res.params["a"] - res.params["b"] * x
    before, after = deviation.loc[:end], deviation.loc[deviation.index > end]
    return {
        "r2": res.rsquared,
        "dw": durbin_watson(before),
        "rmse_before": np.sqrt((before**2).mean()),
        "rmse_after": np.sqrt((after**2).mean()),
        "mean_after": after.mean(),
    }


def fit_break(y: np.ndarray, x: np.ndarray, after: np.ndarray, hac_lags: int):
    """OLS y = a + b x mit eigener Konstante und Steigung je Abschnitt (F21).

    `after` ist True ab dem Bruch. Gibt das Ergebnis (Parameter a1, b1, a2, b2) und den Wald-Test
    von a1 = a2 und b1 = b2 als F-Test zurück, beides mit Newey-West-Fehlern.
    """
    d = np.asarray(after, dtype=float)
    exog = np.column_stack([1 - d, (1 - d) * x, d, d * x])
    res = sm.OLS(y, exog).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags}, use_t=True)
    return res, res.f_test(np.array([[1, 0, -1, 0], [0, 1, 0, -1]]))


def simulate_ar1(
    rho: float, sigma: float, n: int, simulations: int, rng: np.random.Generator
) -> np.ndarray:
    """AR(1)-Reihen u_t = rho u_(t-1) + e_t mit stationärem Startwert, eine je Zeile."""
    u = rng.normal(0.0, sigma, (simulations, n))
    u[:, 0] /= np.sqrt(1 - rho**2)
    for t in range(1, n):
        u[:, t] += rho * u[:, t - 1]
    return u


def simulated_break_test(
    y: pd.Series, x: pd.Series, end: pd.Timestamp, hac_lags: int, simulations: int, seed: int
) -> dict[str, float]:
    """Test auf einen Bruch in Konstante und Steigung nach `end`, p-Wert durch Simulation (F21).

    Unter der Nullhypothese gilt y = a + b x + u ohne Bruch, u folgt einem AR(1)-Prozess.
    rho kommt aus der OLS-Regression der Residuen auf ihren Vormonat, die Schocks sind
    normalverteilt und u startet in der stationären Verteilung.
    p = (1 + Zahl der simulierten F-Werte >= F) / (1 + simulations)
    """
    after = np.asarray(y.index > end)
    y_values, x_values = y.to_numpy(dtype=float), x.to_numpy(dtype=float)
    res, test = fit_break(y_values, x_values, after, hac_lags)
    f_value = float(test.fvalue)

    no_break = sm.OLS(y_values, sm.add_constant(x_values)).fit()
    u = no_break.resid
    rho = (u[1:] @ u[:-1]) / (u[:-1] @ u[:-1])
    if abs(rho) >= 1:
        raise ValueError(f"AR(1)-Koeffizient {rho:.3f} ist nicht stationär")
    sigma = np.std(u[1:] - rho * u[:-1])

    rng = np.random.default_rng(seed)
    exceed = 0
    for sim_u in simulate_ar1(rho, sigma, len(u), simulations, rng):
        _, sim_test = fit_break(no_break.fittedvalues + sim_u, x_values, after, hac_lags)
        exceed += float(sim_test.fvalue) >= f_value
    return {
        "b_before": res.params[1],
        "se_before": res.bse[1],
        "b_after": res.params[3],
        "se_after": res.bse[3],
        "f": f_value,
        "p_standard": float(test.pvalue),
        "p_simulated": (1 + exceed) / (1 + simulations),
        "rho": rho,
    }


def fit_vecm(df: pd.DataFrame, k_ar_diff: int = 1, coint_rank: int = 1, deterministic="ci"):
    """Schätzt ein VECM und gibt das statsmodels-Ergebnis zurück."""
    return VECM(
        df.dropna(), k_ar_diff=k_ar_diff, coint_rank=coint_rank, deterministic=deterministic
    ).fit()


def granger(df: pd.DataFrame, cause: str, effect: str, maxlag: int = 4) -> pd.DataFrame:
    """Granger-Kausalität von `cause` auf `effect` (F-Test je Lag)."""
    res = grangercausalitytests(df[[effect, cause]].dropna(), maxlag=maxlag, verbose=False)
    return pd.DataFrame(
        {lag: {"F": r[0]["ssr_ftest"][0], "p": r[0]["ssr_ftest"][1]} for lag, r in res.items()}
    ).T.rename_axis("Lag")


def oos_r2(actual: pd.Series, forecast: pd.Series, benchmark: pd.Series) -> float:
    """Out-of-sample-R² nach Campbell & Thompson (2008) gegen eine Benchmark-Prognose."""
    d = pd.concat({"a": actual, "f": forecast, "b": benchmark}, axis=1).dropna()
    return 1 - np.sum((d.a - d.f) ** 2) / np.sum((d.a - d.b) ** 2)
