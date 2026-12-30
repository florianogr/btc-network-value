"""Ökonometrische Bausteine: Einheitswurzeltests, Kointegration, Granger, VECM, Bounds-Test,
Prognosen, S2F.
"""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from numpy.exceptions import ComplexWarning
from scipy.stats import norm
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.ardl import UECM, ardl_select_order
from statsmodels.tsa.stattools import adfuller, coint, kpss, zivot_andrews
from statsmodels.tsa.vector_ar.var_model import VAR
from statsmodels.tsa.vector_ar.vecm import VECM, coint_johansen, select_order


def unit_root_tests(x: pd.Series, max_lags: int) -> dict:
    """Einheitswurzeltests einer Reihe, Lags nach AIC (F4, F22).

    ADF und Zivot-Andrews: H0 Einheitswurzel. KPSS: H0 (Trend-)Stationarität. Niveau jeweils mit
    Konstante und Trend, Zivot-Andrews mit Bruch in beiden, Veränderungen mit Konstante.
    KPSS kennt keine AIC-Auswahl und nutzt die automatische Bandbreite von statsmodels. Seine
    p-Werte sind nur zwischen 0,01 und 0,10 tabelliert.
    """
    adf_t, adf_p, *_ = adfuller(x, max_lags, "ct", "AIC", result_object=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InterpolationWarning)
        kpss_stat, kpss_p, *_ = kpss(x, regression="ct", nlags="auto", result_object=False)
    za_t, za_p, _, _, za_break = zivot_andrews(x, maxlag=max_lags, regression="ct", autolag="AIC")
    diff_t, diff_p, *_ = adfuller(x.diff().dropna(), max_lags, "c", "AIC", result_object=False)
    return {
        "adf": adf_t,
        "adf_p": adf_p,
        "kpss": kpss_stat,
        "kpss_p": kpss_p,
        "za": za_t,
        "za_p": za_p,
        "za_break": x.index[za_break],
        "adf_diff": diff_t,
        "adf_diff_p": diff_p,
    }


def cointegration_tests(
    ln_mc: pd.Series,
    ln_fv: pd.Series,
    max_lags: int,
    criterion: str = "aic",
    significance: float = 0.05,
) -> dict:
    """Drei Tests auf eine langfristige Beziehung von ln MC und ln FV (T2, F5, F22, F23).

    - Johansen mit freier Konstante, Trace-Test mit 5-%-Werten. Bestanden nur bei genau einer
      Beziehung und beta > 0 in ln MC = Konstante + beta ln FV. Mindestens ein Lag, weil
      coint_johansen mit k_ar_diff=0 das Niveau von t statt t-1 nutzt.
    - Engle-Granger: ln MC auf ln FV mit Konstante. Bestanden nur bei positiver Steigung.
    - ADF auf ln(MC/FV) mit Konstante. Unterstellt beta = 1, also immer einen positiven
      Zusammenhang.

    `criterion` ("aic" oder "bic") wählt die Lags in allen drei Tests.
    """
    df = pd.DataFrame({"mc": ln_mc, "fv": ln_fv})
    order = select_order(df.to_numpy(), maxlags=max_lags, deterministic="co")
    lags = max(1, int(getattr(order, criterion)))
    with warnings.catch_warnings():
        # statsmodels rechnet intern komplex, die Eigenwerte sind hier reell
        warnings.simplefilter("ignore", ComplexWarning)
        joh = coint_johansen(df, det_order=0, k_ar_diff=lags)
    if np.abs(np.imag(joh.eig)).max() > 1e-10:
        raise ValueError("Johansen: komplexe Eigenwerte")
    beta = float(np.real(-joh.evec[1, 0] / joh.evec[0, 0]))
    one_relation = joh.lr1[0] > joh.cvt[0, 1] and joh.lr1[1] <= joh.cvt[1, 1]

    eg_t, eg_p, _ = coint(df["mc"], df["fv"], trend="c", maxlag=max_lags, autolag=criterion)
    eg_slope = np.polyfit(df["fv"], df["mc"], 1)[0]
    adf_t, adf_p, *_ = adfuller(
        df["mc"] - df["fv"], max_lags, "c", criterion.upper(), result_object=False
    )
    passed = {
        "johansen": bool(one_relation and beta > 0),
        "engle_granger": bool(eg_p < significance and eg_slope > 0),
        "adf": bool(adf_p < significance),
    }
    return {
        "lags": lags,
        "trace0": joh.lr1[0],
        "trace1": joh.lr1[1],
        "crit0": joh.cvt[0, 1],
        "crit1": joh.cvt[1, 1],
        "beta": beta,
        "eg": eg_t,
        "eg_p": eg_p,
        "eg_slope": eg_slope,
        "adf": adf_t,
        "adf_p": adf_p,
        "passed": passed,
        "n_passed": int(sum(passed.values())),
    }


def simulated_cointegration(
    paths: np.ndarray, ln_fv: np.ndarray, max_lags: int, criterion: str, significance: float
) -> pd.DataFrame:
    """Kointegrationstests für künstliche ln MC, eine Zeile je Reihe in `paths` (F31).

    `ln_fv` bleibt unverändert. Spalten: Testwerte trace0, eg und adf, dazu n_passed.
    """
    results = [
        cointegration_tests(path, ln_fv, max_lags, criterion, significance) for path in paths
    ]
    return pd.DataFrame(results)[["trace0", "eg", "adf", "n_passed"]]


def simulated_p_values(real: dict, simulated: pd.DataFrame) -> dict[str, float]:
    """Simulierte p-Werte der echten Testwerte (F31).

    p = (1 + Zahl der künstlichen Reihen mit mindestens so extremem Wert) / (1 + Zahl der Reihen).
    Extrem heißt beim Trace-Test mindestens so groß, bei Engle-Granger und ADF höchstens so groß.
    """
    extreme = {
        "trace0": simulated["trace0"] >= real["trace0"],
        "eg": simulated["eg"] <= real["eg"],
        "adf": simulated["adf"] <= real["adf"],
    }
    return {test: (1 + int(hit.sum())) / (1 + len(simulated)) for test, hit in extreme.items()}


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


def fit_metcalfe(market_cap: pd.Series, addresses: pd.Series, hac_lags: int):
    """OLS ln(MC) = a + b ln(n) über alle Monate, b ist der geschätzte Exponent (F32)."""
    return fit_log_mc(market_cap, np.log(addresses), market_cap.index[-1], hac_lags)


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
    y: pd.Series,
    x: pd.Series,
    end: pd.Timestamp,
    hac_lags: int,
    simulations: int,
    seed: int,
    rho: float | None = None,
) -> dict[str, float]:
    """Test auf einen Bruch in Konstante und Steigung nach `end`, p-Wert durch Simulation (F21).

    Unter der Nullhypothese gilt y = a + b x + u ohne Bruch, u folgt einem AR(1)-Prozess.
    rho kommt aus der OLS-Regression der Residuen auf ihren Vormonat, außer es ist
    vorgegeben. Die Schocks sind normalverteilt und u startet in der stationären Verteilung.
    p = (1 + Zahl der simulierten F-Werte >= F) / (1 + simulations)
    """
    after = np.asarray(y.index > end)
    y_values, x_values = y.to_numpy(dtype=float), x.to_numpy(dtype=float)
    res, test = fit_break(y_values, x_values, after, hac_lags)
    f_value = float(test.fvalue)

    no_break = sm.OLS(y_values, sm.add_constant(x_values)).fit()
    u = no_break.resid
    if rho is None:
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


def lag_matrix(df: pd.DataFrame, lags: int) -> pd.DataFrame:
    """Lags 1 bis `lags` aller Spalten, Spaltennamen "<Spalte>.L<Lag>"."""
    return pd.DataFrame({f"{c}.L{i}": df[c].shift(i) for c in df for i in range(1, lags + 1)})


def wild_bootstrap_test(
    y: pd.Series, restricted: pd.DataFrame, tested: pd.DataFrame, draws: int, seed: int
) -> dict[str, float]:
    """F-Test, ob die Koeffizienten von `tested` null sind, p-Wert mit Wild Bootstrap (F25, F26).

    Unter H0 erklären nur die Regressoren in `restricted` die Reihe y. Jede Ziehung gibt den
    Residuen dieser Regression in jedem Monat ein zufälliges Vorzeichen, die Regressoren bleiben
    fest. Unterschiedlich starke Schwankungen über die Zeit bleiben so erhalten.
    p = (1 + Zahl der gezogenen F-Werte >= F) / (1 + draws)
    """
    y_values = y.to_numpy(dtype=float)
    x0 = restricted.to_numpy(dtype=float)
    x1 = np.column_stack([x0, tested.to_numpy(dtype=float)])
    if np.linalg.matrix_rank(x1) < x1.shape[1]:
        raise ValueError("Regressoren sind linear abhängig")
    q0, q1 = np.linalg.qr(x0)[0], np.linalg.qr(x1)[0]
    n_tested, df_resid = x1.shape[1] - x0.shape[1], len(y_values) - x1.shape[1]

    def f_values(u: np.ndarray) -> np.ndarray:
        total = (u**2).sum(axis=1)
        ssr0 = total - ((u @ q0) ** 2).sum(axis=1)
        ssr1 = total - ((u @ q1) ** 2).sum(axis=1)
        return ((ssr0 - ssr1) / n_tested) / (ssr1 / df_resid)

    # Der angepasste Wert liegt im Raum von x0 und ändert F nicht, die Residuen genügen
    resid = y_values - q0 @ (q0.T @ y_values)
    f_value = f_values(resid[None, :])[0]
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(draws, len(resid)))
    exceed = int((f_values(resid * signs) >= f_value).sum())
    return {"f": float(f_value), "p": (1 + exceed) / (1 + draws)}


def toda_yamamoto(
    ln_mc: pd.Series,
    ln_fv: pd.Series,
    max_lags: int,
    extra_lags: int,
    draws: int,
    seed: int,
    criterion: str = "aic",
    significance: float = 0.05,
) -> dict:
    """Granger-Test nach Toda und Yamamoto in beide Richtungen (T3, F25).

    VAR in Niveaus mit Konstante. `criterion` wählt p (mindestens 1), geschätzt wird mit
    p + extra_lags Lags, getestet werden nur die ersten p Lags der anderen Reihe.
    """
    df = pd.DataFrame({"mc": ln_mc, "fv": ln_fv})
    order = VAR(df.to_numpy()).select_order(max_lags, trend="c")
    lags = max(1, int(getattr(order, criterion)))
    x = lag_matrix(df, lags + extra_lags).dropna()
    x.insert(0, "const", 1.0)

    def test(cause: str, effect: str) -> dict[str, float]:
        tested = [f"{cause}.L{i}" for i in range(1, lags + 1)]
        restricted = x[[c for c in x.columns if c not in tested]]
        return wild_bootstrap_test(df.loc[x.index, effect], restricted, x[tested], draws, seed)

    mc_to_fv, fv_to_mc = test("mc", "fv"), test("fv", "mc")
    result = {
        (True, False): "metric follows MC",
        (False, True): "MC follows metric",
        (True, True): "both",
        (False, False): "none",
    }[mc_to_fv["p"] < significance, fv_to_mc["p"] < significance]
    return {"lags": lags, "mc_to_fv": mc_to_fv, "fv_to_mc": fv_to_mc, "result": result}


def fit_vecm(df: pd.DataFrame, k_ar_diff: int = 1, coint_rank: int = 1, deterministic="co"):
    """Schätzt ein VECM mit freier Konstante (F4) und gibt das statsmodels-Ergebnis zurück."""
    return VECM(
        df.dropna(), k_ar_diff=k_ar_diff, coint_rank=coint_rank, deterministic=deterministic
    ).fit()


def vecm_beta(ln_mc: pd.Series, ln_fv: pd.Series, lags: int) -> float:
    """Beta in ln MC = Konstante + Beta ln FV aus dem VECM (F26)."""
    df = pd.DataFrame({"mc": ln_mc, "fv": ln_fv}).reset_index(drop=True)
    vector = fit_vecm(df, k_ar_diff=lags).beta[:, 0]
    return float(-vector[1] / vector[0])


def adjustment(
    ln_mc: pd.Series, ln_fv: pd.Series, beta: float, lags: int, draws: int, seed: int
) -> dict[str, dict[str, float]]:
    """Anpassung alpha von ln MC ("mc") und ln FV ("fv") an die Abweichung des Vormonats (F26).

    OLS der Veränderung auf Konstante, ln MC - beta ln FV im Vormonat und `lags` Lags beider
    Veränderungen. Zweiseitiger p-Wert mit Wild Bootstrap unter alpha = 0 (F = t²).
    alpha < 0 bei ln MC: Der Markt korrigiert. alpha > 0 bei ln FV: Die Kennzahl korrigiert.
    """
    df = pd.DataFrame({"mc": ln_mc, "fv": ln_fv})
    changes = df.diff()
    x = lag_matrix(changes, lags)
    x.insert(0, "const", 1.0)
    x["deviation"] = (df["mc"] - beta * df["fv"]).shift(1)
    x = x.dropna()
    restricted = x.drop(columns="deviation")
    out = {}
    for col in df:
        y = changes.loc[x.index, col]
        coef = np.linalg.lstsq(x.to_numpy(), y.to_numpy(), rcond=None)[0]
        test = wild_bootstrap_test(y, restricted, x[["deviation"]], draws, seed)
        out[col] = {"alpha": float(coef[-1])} | test
    return out


def bounds_test(
    ln_mc: pd.Series, ln_fv: pd.Series, max_lags: int, lower: float, upper: float
) -> dict:
    """ARDL-Bounds-Test von ln MC auf ln FV mit freier Konstante, Fall 3 (F4, F27).

    Lags beider Reihen nach AIC, mindestens je einer, damit beide Niveaus des Vormonats im
    Modell stehen. `lower` und `upper` sind die Grenzen des F-Werts.
    """
    df = pd.DataFrame({"mc": ln_mc, "fv": ln_fv}).reset_index(drop=True)
    mc, fv = df["mc"], df[["fv"]]
    order = ardl_select_order(mc, max_lags, fv, max_lags, trend="c", ic="aic").model
    lags_mc = max(order.ar_lags or [1])
    lags_fv = max(1, *order.dl_lags.get("fv", [1]))
    res = UECM(mc, lags_mc, fv, {"fv": lags_fv}, trend="c").fit()
    f_value = float(res.bounds_test(case=3).statistic)
    result = "yes" if f_value > upper else "no" if f_value < lower else "inconclusive"
    return {
        "lags_mc": lags_mc,
        "lags_fv": lags_fv,
        "f": f_value,
        "beta": float(-res.params["fv.L1"] / res.params["mc.L1"]),
        "result": result,
    }


def first_origin(index: pd.DatetimeIndex, oos_start: pd.Timestamp) -> pd.Timestamp:
    """Letztes Monatsende vor der Out-of-sample-Phase, dort entsteht die erste Prognose (F6)."""
    return index[index < oos_start][-1]


def expanding_forecasts(
    ln_mc: pd.Series, regressors: pd.DataFrame, horizon: int, first_origin: pd.Timestamp
) -> pd.Series:
    """Prognosen der Veränderung von ln MC über `horizon` Monate, wachsendes Fenster (F6).

    An jedem Monatsende t ab `first_origin` OLS mit Konstante auf allen Paaren, deren Zielwert in t
    schon bekannt ist: Regressor aus Monat s, Veränderung von s bis s + horizon, s + horizon <= t.
    Ohne Spalten in `regressors` ist die Prognose der historische Mittelwert.
    Index ist das Monatsende t der Prognose, auch wenn der Zielwert noch nicht bekannt ist.
    """
    y = (ln_mc.shift(-horizon) - ln_mc).to_numpy()
    x = np.column_stack([np.ones(len(ln_mc)), regressors.loc[ln_mc.index].to_numpy(dtype=float)])
    origins = np.flatnonzero(ln_mc.index >= first_origin)
    values = []
    for t in origins:
        known = t - horizon + 1  # letztes Paar: s = t - horizon
        coef = np.linalg.lstsq(x[:known], y[:known], rcond=None)[0]
        values.append(x[t] @ coef)
    return pd.Series(values, index=ln_mc.index[origins])


def clark_west(
    actual: pd.Series, benchmark: pd.Series, forecast: pd.Series, hac_lags: int
) -> float:
    """Einseitiger p-Wert nach Clark und West (2007) für verschachtelte Modelle (F28).

    H0: Das größere Modell prognostiziert nicht besser. Mittelwert von
    e0² - (e1² - (Prognose0 - Prognose1)²) mit Newey-West-Fehlern, Normalverteilung.
    """
    f = (actual - benchmark) ** 2 - (actual - forecast) ** 2 + (benchmark - forecast) ** 2
    res = sm.OLS(f.to_numpy(), np.ones(len(f))).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})
    return float(norm.sf(res.tvalues[0]))


def compare_forecasts(
    ln_mc: pd.Series,
    benchmark: pd.DataFrame,
    metric: pd.Series,
    horizon: int,
    first_origin: pd.Timestamp,
) -> dict:
    """Prognosen ohne und mit Kennzahl: OOS-R² und Clark-West-Test (T4, F28).

    `benchmark` enthält die Regressoren des Vergleichsmodells, ohne Spalten nur die Konstante.
    `errors` sind die Prognosefehler beider Modelle, Index ist der Zielmonat.
    """
    actual = (ln_mc.shift(-horizon) - ln_mc).rename("actual")
    df = pd.DataFrame(
        {
            "actual": actual,
            "without": expanding_forecasts(ln_mc, benchmark, horizon, first_origin),
            "with": expanding_forecasts(
                ln_mc, benchmark.assign(metric=metric), horizon, first_origin
            ),
        }
    ).dropna()
    errors = df[["without", "with"]].rsub(df["actual"], axis=0)
    errors.index = ln_mc.index[ln_mc.index.get_indexer(df.index) + horizon]
    return {
        "n": len(df),
        "r2": oos_r2(df["actual"], df["with"], df["without"]),
        "p": clark_west(df["actual"], df["without"], df["with"], horizon - 1),
        "errors": errors,
    }


def prediction_passed(comparisons: list[dict], significance: float = 0.05) -> bool:
    """Kriterium bestanden: OOS-R² über null und p unter dem Testniveau in allen Vergleichen."""
    return all(c["r2"] > 0 and c["p"] < significance for c in comparisons)


def growth_paths(ln_mc: pd.Series, clock: pd.Series) -> pd.DataFrame:
    """Erwartetes Wachstum von ln MC je Monat für die Kontrollrechnungen (F29, F31).

    constant: Mittelwert von Δln MC. slowing: Regression von Δln MC auf Konstante und Δclock,
    `clock` ist ln(Tage seit dem ersten Block).
    """
    changes = pd.DataFrame({"y": ln_mc.diff(), "x": clock.diff()}).dropna()
    slowing = sm.OLS(changes["y"], sm.add_constant(changes["x"])).fit().fittedvalues
    return pd.DataFrame({"constant": changes["y"].mean(), "slowing": slowing})


def simulate_ln_mc(ln_mc: pd.Series, growth: pd.Series, simulations: int, seed: int) -> np.ndarray:
    """Künstliche Reihen für ln MC, eine je Zeile, Spalten wie `ln_mc` (F29, F31).

    Δln MC = Wachstum + Abweichung, die Abweichung aus den Daten bekommt in jedem Monat ein
    zufälliges Vorzeichen. Werte vor dem ersten Monat in `growth` bleiben wie in den Daten.
    """
    deviation = (ln_mc.diff().loc[growth.index] - growth).to_numpy()
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(simulations, len(growth)))
    history = ln_mc.loc[ln_mc.index < growth.index[0]].to_numpy()
    paths = history[-1] + np.cumsum(growth.to_numpy() + signs * deviation, axis=1)
    return np.hstack([np.tile(history, (simulations, 1)), paths])


def batch_forecasts(y: np.ndarray, x: np.ndarray, horizon: int, start: int) -> np.ndarray:
    """Wie expanding_forecasts, aber für viele Reihen zugleich.

    y ist die Veränderung über `horizon` Monate (Reihen x Monate), x enthält die Regressoren samt
    Konstante (Reihen x Monate x Regressoren), `start` ist die Position der ersten Prognose.
    Laufende Summen von x'x und x'y ersetzen die einzelnen Regressionen.
    """
    xx = np.cumsum(x[:, :, :, None] * x[:, :, None, :], axis=1)
    xy = np.cumsum(x * y[:, :, None], axis=1)
    origins = np.arange(start, y.shape[1] - horizon)
    last_known = origins - horizon
    coef = np.linalg.solve(xx[:, last_known], xy[:, last_known][..., None])[..., 0]
    return (x[:, origins] * coef).sum(axis=2)


def batch_prediction_passed(
    ln_mc: np.ndarray,
    ln_fv: np.ndarray,
    momentum_months: int,
    horizon: int,
    start: int,
    significance: float = 0.05,
) -> np.ndarray:
    """T4 für viele Reihen zugleich: True, wo die Kennzahl ln(MC/FV) besteht (F28, F29).

    `ln_mc` hat vor dem ersten Monat von `ln_fv` noch `momentum_months` Spalten Vorlauf. Gleiche
    Rechnung wie compare_forecasts gegen Mittelwert und Momentum mit prediction_passed.
    """
    momentum = ln_mc[:, momentum_months:] - ln_mc[:, :-momentum_months]
    mc = ln_mc[:, momentum_months:]
    metric, const = mc - ln_fv, np.ones_like(mc)
    y = np.zeros_like(mc)  # die letzten `horizon` Spalten werden nie benutzt
    y[:, :-horizon] = mc[:, horizon:] - mc[:, :-horizon]
    actual = y[:, start:-horizon]
    passed = np.ones(len(mc), dtype=bool)
    for benchmark in ([const], [const, momentum]):
        without = batch_forecasts(y, np.stack(benchmark, axis=2), horizon, start)
        with_metric = batch_forecasts(y, np.stack([*benchmark, metric], axis=2), horizon, start)
        e0, e1 = (actual - without) ** 2, (actual - with_metric) ** 2
        f = e0 - e1 + (without - with_metric) ** 2
        mean = f.mean(axis=1)
        u = f - mean[:, None]
        variance = (u**2).sum(axis=1)  # Newey-West mit horizon - 1 Lags
        for lag in range(1, horizon):
            variance += 2 * (1 - lag / horizon) * (u[:, lag:] * u[:, :-lag]).sum(axis=1)
        p = norm.sf(mean / np.sqrt(variance) * f.shape[1])
        passed &= (e1.sum(axis=1) < e0.sum(axis=1)) & (p < significance)
    return passed


def classify(tests_passed: int, min_tests: int, direction: str, predicts: bool) -> dict[str, bool]:
    """Einordnung einer Kennzahl in der Ergebnistabelle (T6, F30).

    Explains: genug bestandene Kointegrationstests. Tracks: Die Kennzahl folgt der MC und nicht
    umgekehrt. Predicts: T4 bestanden (F28).
    """
    return {
        "Explains": tests_passed >= min_tests,
        "Tracks": direction == "metric follows MC",
        "Predicts": predicts,
    }


def oos_r2(actual: pd.Series, forecast: pd.Series, benchmark: pd.Series) -> float:
    """Out-of-sample-R² nach Campbell & Thompson (2008) gegen eine Benchmark-Prognose."""
    d = pd.concat({"a": actual, "f": forecast, "b": benchmark}, axis=1).dropna()
    return 1 - np.sum((d.a - d.f) ** 2) / np.sum((d.a - d.b) ** 2)
