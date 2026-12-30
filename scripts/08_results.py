"""Ergebnistabelle für Abschnitt 3.1: Explains, Tracks und Predicts je Methode (F13, T6, F30).

Ausgabe: output/tables/results.tex. Rechnet mit denselben Funktionen wie die Einzeltabellen.
"""

import numpy as np
import pandas as pd

from nvm import config, data, econometrics, metrics, plotting


def result_row(panel: pd.DataFrame, col: str) -> dict:
    """Fit, Kointegration und Prognose einer Reihe, dazu die Einordnung (T6).

    Die Richtung steckt in „Tracks“, Einzelheiten stehen in dynamics.tex.
    """
    ln_mc, ln_fv = np.log(panel["CapMrktCurUSD"]), np.log(panel[col])
    fit = metrics.fit_statistics(panel["CapMrktCurUSD"], panel[col])
    row = {
        ("Fit (R²)", "Levels"): f"{fit['r2']:.2f}",
        ("Fit (R²)", "Changes"): f"{fit['r2_change']:.2f}",
    }
    names = [
        ("Cointegration", "tests passed"),
        ("Forecast vs. momentum", "R² (%)"),
        ("Forecast vs. momentum", "p"),
        ("Criteria", "Explains"),
        ("Criteria", "Tracks"),
        ("Criteria", "Predicts"),
    ]
    if col not in config.TEST_SERIES:  # Stock-to-Flow: nur der Fit (F10)
        return row | dict.fromkeys(names, "--")

    cointegration = econometrics.cointegration_tests(
        ln_mc, ln_fv, config.MAX_LAGS, "aic", config.SIGNIFICANCE
    )
    direction = econometrics.toda_yamamoto(
        ln_mc,
        ln_fv,
        config.MAX_LAGS,
        config.EXTRA_LAGS,
        config.BOOTSTRAP_DRAWS,
        config.BOOTSTRAP_SEED,
        "aic",
        config.SIGNIFICANCE,
    )["result"]
    mean, momentum = (
        econometrics.compare_forecasts(
            ln_mc,
            benchmark,
            ln_mc - ln_fv,
            config.FORECAST_HORIZONS[0],
            econometrics.first_origin(panel.index, config.OOS_START),
        )
        for benchmark in (panel[[]], panel[["momentum"]])
    )
    criteria = econometrics.classify(
        cointegration["n_passed"],
        config.MIN_TESTS_PASSED,
        direction,
        econometrics.prediction_passed([mean, momentum], config.SIGNIFICANCE),
    )
    values = [
        f"{cointegration['n_passed']}/{len(cointegration['passed'])}",
        f"{100 * momentum['r2']:z.1f}",
        plotting.format_p(momentum["p"]),
        *("yes" if met else "no" for met in criteria.values()),
    ]
    return row | dict(zip(names, values, strict=True))


def main() -> None:
    panel = data.load_panel("monthly")
    rows = {name: result_row(panel, col) for col, name in config.RESULT_SERIES.items()}
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    plotting.save_table(df, "results", column_format="lrrrrrlll", multicolumn_format="c")


if __name__ == "__main__":
    main()
