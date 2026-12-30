"""Kriterium 1 (Fit) und Kriterium 2 (langfristige Beziehung) für die Fair Values (T1, T2).

Ausgaben: output/tables/fit.tex, unit_roots.tex und cointegration.tex.
"""

import numpy as np
import pandas as pd

from nvm import config, data, econometrics, metrics, plotting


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


def cointegration_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Johansen, Engle-Granger und ADF auf ln(MC/FV), Zahl der bestandenen Tests (T2, F23)."""
    names = {col: config.METHODS[col] for col in config.COINTEGRATION_METHODS}
    ln_mc = np.log(panel["CapMrktCurUSD"])
    rows = {}
    for col, name in (names | config.COMPARISONS).items():
        aic, bic = (
            econometrics.cointegration_tests(
                ln_mc, np.log(panel[col]), config.MAX_LAGS, criterion, config.SIGNIFICANCE
            )
            for criterion in ("aic", "bic")
        )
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


def main() -> None:
    panel = data.load_panel("monthly")
    tables = {
        "fit": fit_table(panel),
        "unit_roots": unit_root_table(panel),
        "cointegration": cointegration_table(panel),
    }
    for name, df in tables.items():
        plotting.save_table(
            df,
            name,
            float_format="%.2f",
            column_format="l" + "r" * df.shape[1],
            multicolumn_format="c",
        )
    # TODO: VECM schätzen, Anpassungskoeffizienten tabellieren, Abbildungen


if __name__ == "__main__":
    main()
