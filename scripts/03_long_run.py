"""Kriterium 1 (Fit) und Kriterium 2 (langfristige Beziehung) für die Fair Values (T1, T2).

Dazu die Kontrollrechnung zu Kriterium 2 (F31) und die Robustheit von Metcalfe (F18, F32).
Ausgaben: output/tables/fit.tex, unit_roots.tex, cointegration.tex,
cointegration_false_alarms.tex und metcalfe_robustness.tex.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from nvm import config, data, econometrics, metrics, plotting, simulation


def fit_table(panel: pd.DataFrame) -> pd.DataFrame:
    """R² und RMSE von ln(MC/FV) im Niveau und in Monatsveränderungen (T1)."""
    columns = {
        "r2": ("Levels", "R²"),
        "rmse": ("Levels", "RMSE"),
        "r2_change": ("Monthly changes", "R²"),
        "rmse_change": ("Monthly changes", "RMSE"),
    }
    rows = {
        name: metrics.fit_statistics(panel["CapMrktCurUSD"], panel[col])
        for col, name in (config.METHODS | config.COMPARISONS).items()
    }
    df = pd.DataFrame.from_dict(rows, orient="index")[list(columns)]
    df.columns = pd.MultiIndex.from_tuples(columns.values())
    return df


def unit_root_table(panel: pd.DataFrame) -> pd.DataFrame:
    """ADF, KPSS und Zivot-Andrews für ln MC und die ln FV (F4)."""
    series = {"ln MC": "CapMrktCurUSD"}
    series |= {f"ln FV {config.METHODS[col]}": col for col in config.COINTEGRATION_METHODS}
    rows = {}
    for name, col in series.items():
        t = econometrics.unit_root_tests(np.log(panel[col]), config.MAX_LAGS)
        rows[name] = {
            ("ADF", "t"): f"{t['adf']:.2f}",
            ("ADF", "p"): plotting.format_p(t["adf_p"]),
            ("KPSS", "Stat."): f"{t['kpss']:.2f}",
            ("KPSS", "p"): plotting.format_p(t["kpss_p"], lower=0.01, upper=0.10),
            ("Zivot-Andrews", "t"): f"{t['za']:.2f}",
            ("Zivot-Andrews", "p"): plotting.format_p(t["za_p"]),
            ("Zivot-Andrews", "Break"): f"{t['za_break']:%m/%Y}",
            ("ADF, changes", "t"): f"{t['adf_diff']:.2f}",
            ("ADF, changes", "p"): plotting.format_p(t["adf_diff_p"]),
        }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def aic_and_bic(ln_mc: pd.Series, ln_fv: pd.Series) -> dict[str, dict]:
    """Kointegrationstests mit Lags nach AIC und nach BIC (T2, F22)."""
    return {
        criterion: econometrics.cointegration_tests(
            ln_mc, ln_fv, config.MAX_LAGS, criterion, config.SIGNIFICANCE
        )
        for criterion in ("aic", "bic")
    }


def cointegration_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Johansen, Engle-Granger und ADF auf ln(MC/FV), Zahl der bestandenen Tests (T2, F5, F23)."""
    ln_mc = np.log(panel["CapMrktCurUSD"])
    rows = {}
    for col, name in config.TEST_SERIES.items():
        aic, bic = aic_and_bic(ln_mc, np.log(panel[col])).values()
        rows[name] = {
            ("Johansen", "Lags"): f"{aic['lags']}",
            ("Johansen", "r = 0"): f"{aic['trace0']:.2f}",
            ("Johansen", "r <= 1"): f"{aic['trace1']:.2f}",
            ("Johansen", "Beta"): f"{aic['beta']:.2f}",
            ("Engle-Granger", "t"): f"{aic['eg']:.2f}",
            ("Engle-Granger", "p"): plotting.format_p(aic["eg_p"]),
            ("ADF of ln(MC/FV)", "t"): f"{aic['adf']:.2f}",
            ("ADF of ln(MC/FV)", "p"): plotting.format_p(aic["adf_p"]),
            ("Tests passed", "AIC"): f"{aic['n_passed']}",
            ("Tests passed", "BIC"): f"{bic['n_passed']}",
        }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.loc["5% critical value"] = ""
    df.loc["5% critical value", ("Johansen", "r = 0")] = f"{aic['crit0']:.2f}"
    df.loc["5% critical value", ("Johansen", "r <= 1")] = f"{aic['crit1']:.2f}"
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def false_alarm_cells(real: dict, simulated: pd.DataFrame, label: str) -> dict:
    """Anteil bestandener künstlicher Reihen und simulierte p-Werte für AIC oder BIC (F31).

    EG steht für Engle-Granger, ausgeschrieben wird die Tabelle zu breit.
    """
    share = 100 * (simulated["n_passed"] >= config.MIN_TESTS_PASSED).mean()
    p = econometrics.simulated_p_values(real, simulated)
    return {
        (label, "Passed", "(%)"): f"{share:.1f}",
        (label, "Simulated p", "Johansen"): plotting.format_p(p["trace0"]),
        (label, "Simulated p", "EG"): plotting.format_p(p["eg"]),
        (label, "Simulated p", "ADF"): plotting.format_p(p["adf"]),
    }


def false_alarm_table(panel: pd.DataFrame, simulations: int) -> pd.DataFrame:
    """Wie oft besteht ein Fair Value Kriterium 2 ohne Bezug zur MC (F31)?

    Die Tests laufen je Wachstum, Reihe und Lag-Kriterium in einem eigenen Prozess.
    """
    ln_mc = np.log(panel["CapMrktCurUSD"])
    ln_fv = np.log(panel[config.COINTEGRATION_FALSE_ALARM_SERIES])
    real = {col: aic_and_bic(ln_mc, ln_fv[col]) for col in ln_fv}
    rows = {}
    with ProcessPoolExecutor(config.WORKERS) as pool:
        jobs = {
            (growth, col, criterion): pool.submit(
                econometrics.simulated_cointegration,
                paths[:, config.MOMENTUM_MONTHS :],  # nur die Stichprobe, ohne 2011
                ln_fv[col].to_numpy(),
                config.MAX_LAGS,
                criterion,
                config.SIGNIFICANCE,
            )
            for growth, paths in simulation.artificial_ln_mc(simulations).items()
            for col in ln_fv
            for criterion in ("aic", "bic")
        }
        for (growth, col, criterion), job in jobs.items():
            row = rows.setdefault((growth.capitalize(), config.TEST_SERIES[col]), {})
            row |= false_alarm_cells(real[col][criterion], job.result(), criterion.upper())
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.index.names = ["Growth", "Series"]
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def metcalfe_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Metcalfe mit Tageswert der Adressen und mit geschätztem Exponenten (K4, F18, F32)."""
    mc, ln_mc = panel["CapMrktCurUSD"], np.log(panel["CapMrktCurUSD"])
    addresses = np.sqrt(panel["metcalfe"])  # 30-Tage-Mittel n, das Panel enthält n²
    ols = econometrics.fit_metcalfe(mc, addresses, config.METCALFE_HAC_LAGS)
    a, b = ols.params["a"], ols.params["b"]
    daily = panel[["metcalfe_daily"]]
    fixed, estimated = "2", f"{b:.2f} ({ols.bse['b']:.2f})"
    variants = {
        "30-day mean of addresses": (fixed, panel["fv_metcalfe"]),
        "Daily addresses": (fixed, (daily * metrics.scale_factors(mc, daily))["metcalfe_daily"]),
        "30-day mean, estimated exponent": (estimated, np.exp(a) * addresses**b),
    }
    rows = {}
    for name, (exponent, fv) in variants.items():
        aic, bic = aic_and_bic(ln_mc, np.log(fv)).values()
        # Der ADF-Test auf ln(MC/FV) gilt nur für einen festen Exponenten
        passed = [f"{t['n_passed']}" if exponent == fixed else "--" for t in (aic, bic)]
        rows[name] = {
            ("Exponent", "(s.e.)"): exponent,
            ("R²", "levels"): f"{metrics.fit_statistics(mc, fv)['r2']:.2f}",
            ("Engle-Granger", "p"): plotting.format_p(aic["eg_p"]),
            ("Tests passed", "AIC"): passed[0],
            ("Tests passed", "BIC"): passed[1],
        }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def main() -> None:
    panel = data.load_panel("monthly")
    tables = {
        "fit": fit_table(panel),
        "unit_roots": unit_root_table(panel),
        "cointegration": cointegration_table(panel),
        "cointegration_false_alarms": false_alarm_table(panel, config.FALSE_ALARM_SERIES),
        "metcalfe_robustness": metcalfe_table(panel),
    }
    for name, df in tables.items():
        plotting.save_table(
            df,
            name,
            float_format="%.2f",
            column_format="l" * df.index.nlevels + "r" * df.shape[1],
            multicolumn_format="c",
            multirow=False,
        )


if __name__ == "__main__":
    main()
