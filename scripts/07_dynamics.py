"""Kriterium 3, erster Teil: Wer folgt wem, Markt oder Kennzahl (T3)?

Ausgaben: output/tables/dynamics.tex, vecm.tex und bounds.tex.
"""

import numpy as np
import pandas as pd

from nvm import config, data, econometrics, plotting


def dynamics_table(ln_mc: pd.Series, ln_fv: pd.DataFrame) -> pd.DataFrame:
    """Granger-Tests nach Toda und Yamamoto in beide Richtungen, Lags nach AIC und BIC (F25)."""
    rows = {}
    for col, name in config.TEST_SERIES.items():
        aic, bic = (
            econometrics.toda_yamamoto(
                ln_mc,
                ln_fv[col],
                config.MAX_LAGS,
                config.EXTRA_LAGS,
                config.BOOTSTRAP_DRAWS,
                config.BOOTSTRAP_SEED,
                criterion,
                config.SIGNIFICANCE,
            )
            for criterion in ("aic", "bic")
        )
        rows[name] = {
            ("Lags", "AIC"): f"{aic['lags']}",
            ("Lags", "BIC"): f"{bic['lags']}",
            ("p-value (AIC)", "MC to metric"): plotting.format_p(aic["mc_to_fv"]["p"]),
            ("p-value (AIC)", "Metric to MC"): plotting.format_p(aic["fv_to_mc"]["p"]),
            ("Result (5% level)", "AIC"): aic["result"],
            ("Result (5% level)", "BIC"): bic["result"],
        }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def vecm_table(ln_mc: pd.Series, ln_fv: pd.DataFrame) -> pd.DataFrame:
    """Anpassung an die Abweichung für Reihen, die Kriterium 2 mit AIC erfüllen (F26)."""
    rows = {}
    for col, name in config.TEST_SERIES.items():
        crit2 = econometrics.cointegration_tests(
            ln_mc, ln_fv[col], config.MAX_LAGS, "aic", config.SIGNIFICANCE
        )
        if crit2["n_passed"] < config.MIN_TESTS_PASSED:
            continue
        lags = crit2["lags"]
        estimated = econometrics.vecm_beta(ln_mc, ln_fv[col], lags)
        for label, beta in {"estimated": estimated, "fixed": 1.0}.items():
            alpha = econometrics.adjustment(
                ln_mc, ln_fv[col], beta, lags, config.BOOTSTRAP_DRAWS, config.BOOTSTRAP_SEED
            )
            rows[name, label] = {
                ("", "Lags"): f"{lags}",
                ("", "Beta"): f"{beta:.2f}",
                ("Adjustment of MC", "Alpha"): f"{alpha['mc']['alpha']:.3f}",
                ("Adjustment of MC", "p"): plotting.format_p(alpha["mc"]["p"]),
                ("Adjustment of metric", "Alpha"): f"{alpha['fv']['alpha']:.3f}",
                ("Adjustment of metric", "p"): plotting.format_p(alpha["fv"]["p"]),
            }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def bounds_table(ln_mc: pd.Series, ln_fv: pd.DataFrame) -> pd.DataFrame:
    """ARDL-Bounds-Test von ln MC auf ln FV (F4, F27)."""
    rows = {}
    for col, name in config.TEST_SERIES.items():
        t = econometrics.bounds_test(
            ln_mc, ln_fv[col], config.MAX_LAGS, config.BOUNDS_LOWER, config.BOUNDS_UPPER
        )
        rows[name] = {
            "Lags MC": f"{t['lags_mc']}",
            "Lags metric": f"{t['lags_fv']}",
            "F": f"{t['f']:.2f}",
            "Long-run beta": f"{t['beta']:.2f}",
            "Relationship": t["result"],
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def main() -> None:
    panel = data.load_panel("monthly")
    ln_mc = np.log(panel["CapMrktCurUSD"])
    ln_fv = np.log(panel[list(config.TEST_SERIES)])
    tables = {
        "dynamics": (dynamics_table(ln_mc, ln_fv), "lrrrrll"),
        "vecm": (vecm_table(ln_mc, ln_fv), "llrrrrrr"),
        "bounds": (bounds_table(ln_mc, ln_fv), "lrrrrl"),
    }
    for name, (df, column_format) in tables.items():
        plotting.save_table(
            df, name, column_format=column_format, multicolumn_format="c", multirow=False
        )


if __name__ == "__main__":
    main()
