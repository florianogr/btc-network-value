"""Stock-to-Flow nach PlanB (2019): Nachbau, Placebo und Strukturbruch (F11, F19, F20, F21).

Ausgaben: output/tables/s2f_replication.tex, s2f_placebo.tex und s2f_break.tex,
output/figures/s2f.pdf.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from nvm import config, data, econometrics, plotting

BEFORE = f"Until {config.S2F_FIT_END:%m/%Y}"
AFTER = f"From {config.S2F_FIT_END + pd.Timedelta(days=1):%m/%Y}"


def log_days(index: pd.DatetimeIndex) -> pd.Series:
    """ln(Tage seit dem ersten Block), enthält keine Information über die Knappheit (F20)."""
    return pd.Series(np.log((index - config.GENESIS_DATE).days), index=index)


def replication_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Unsere Schätzung neben den veröffentlichten Werten, Standardfehler in Klammern."""
    res = econometrics.fit_s2f(
        panel["CapMrktCurUSD"], panel["sf_planb"], config.S2F_FIT_END, config.S2F_HAC_LAGS
    )
    ref = config.PLANB_2019
    rows = {
        "Sample": (
            f"{config.S2F_START:%m/%Y}--{config.S2F_FIT_END:%m/%Y}",
            f"{ref['start']:%m/%Y}--{ref['end']:%m/%Y}",
        ),
        "Months": (f"{res.nobs:.0f}", f"{ref['months']}"),
        "Constant": (f"{res.params['a']:.2f}", f"{ref['constant']}"),
        "Constant (s.e.)": (f"({res.bse['a']:.2f})", ""),
        "Exponent": (f"{res.params['b']:.2f}", f"{ref['exponent']}"),
        "Exponent (s.e.)": (f"({res.bse['b']:.2f})", ""),
        "R²": (f"{res.rsquared:.2f}", f"{ref['r2']}"),
    }
    return pd.DataFrame.from_dict(rows, orient="index", columns=["Our estimate", "PlanB (2019)"])


def placebo_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Stock-to-Flow gegen zwei reine Zeittrends und den 365-Tage-Zufluss (F20)."""
    models = {
        "Stock-to-flow (monthly flow)": np.log(panel["sf_planb"]),
        "Month number": pd.Series(np.arange(len(panel), dtype=float), index=panel.index),
        "ln(days since first block)": log_days(panel.index),
        "Stock-to-flow (365-day flow)": np.log(panel["sf"]),
    }
    columns = {
        "r2": (BEFORE, "R²"),
        "dw": (BEFORE, "DW"),
        "rmse_before": (BEFORE, "RMSE"),
        "rmse_after": (AFTER, "RMSE"),
        "mean_after": (AFTER, "Mean"),
    }
    rows = {
        name: econometrics.fit_quality(
            panel["CapMrktCurUSD"], x, config.S2F_FIT_END, config.S2F_HAC_LAGS
        )
        for name, x in models.items()
    }
    df = pd.DataFrame.from_dict(rows, orient="index")[list(columns)]
    df.columns = pd.MultiIndex.from_tuples(columns.values())
    return df


def break_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Bruch in Konstante und Exponent nach dem Ende der Schätzung (F21)."""
    y, x = np.log(panel["CapMrktCurUSD"]), np.log(panel["sf_planb"])
    fixed = (config.S2F_FIT_END, config.S2F_HAC_LAGS)
    test = econometrics.simulated_break_test(y, x, *fixed, config.S2F_SIMULATIONS, config.S2F_SEED)
    # Derselbe Test mit vorgegebener, höherer Persistenz der Fehler
    persistence = {
        f"p-value (simulated, persistence {rho})": econometrics.simulated_break_test(
            y, x, *fixed, config.S2F_PERSISTENCE_SIMULATIONS, config.S2F_SEED, rho=rho
        )["p_simulated"]
        for rho in config.S2F_PERSISTENCE
    }
    rows = {
        f"Exponent {BEFORE.lower()}": f"{test['b_before']:.2f}",
        f"Exponent {BEFORE.lower()} (s.e.)": f"({test['se_before']:.2f})",
        f"Exponent {AFTER.lower()}": f"{test['b_after']:.2f}",
        f"Exponent {AFTER.lower()} (s.e.)": f"({test['se_after']:.2f})",
        "F statistic": f"{test['f']:.2f}",
        "p-value (standard)": plotting.format_p(test["p_standard"]),
        f"p-value (simulated, estimated persistence {test['rho']:.2f})": (
            f"{test['p_simulated']:.3f}"
        ),
        **{name: f"{p:.3f}" for name, p in persistence.items()},
        "Months": f"{len(panel)}",
    }
    return pd.DataFrame.from_dict(rows, orient="index", columns=["Estimate"])


def figure(panel: pd.DataFrame):
    """Marktkapitalisierung, Fair Value und Zeittrend auf log-Skala (F19, F20)."""
    x = log_days(panel.index)
    trend = econometrics.fit_log_mc(
        panel["CapMrktCurUSD"], x, config.S2F_FIT_END, config.S2F_HAC_LAGS
    ).params
    fv_trend = np.exp(trend["a"] + trend["b"] * x)

    fig, ax = plt.subplots(figsize=(6.0, 4.0), layout="constrained")
    ax.plot(panel.index, panel["CapMrktCurUSD"] / 1e9, "-", color="black", label="Market cap")
    ax.plot(
        panel.index,
        panel["fv_s2f"] / 1e9,
        "--",
        color="#555555",
        label="Fair value (stock-to-flow)",
    )
    # Breite hellgraue Linie im Hintergrund, in Graustufen klar von den anderen zu trennen
    ax.plot(
        panel.index,
        fv_trend / 1e9,
        "-",
        color="#aaaaaa",
        linewidth=2.2,
        zorder=1.8,
        label="Fair value (ln days)",
    )
    plotting.mark_events(ax, etf=False, halving_label="Halving")
    plotting.mark_fit_end(ax, config.S2F_FIT_END)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter("{x:,g}")
    ax.set_xlim(config.S2F_START, config.SAMPLE_END)
    ax.set_ylabel("USD billion (log scale)")
    plotting.shared_legend(fig, [ax], ncols=2)
    return fig


def main() -> None:
    panel = data.load_panel("s2f")
    plotting.save_table(replication_table(panel), "s2f_replication", column_format="lrr")
    plotting.save_table(
        placebo_table(panel), "s2f_placebo", float_format="%.2f", multicolumn_format="c"
    )
    plotting.save_table(break_table(panel), "s2f_break", column_format="lr")
    plotting.save_figure(figure(panel), "s2f")


if __name__ == "__main__":
    main()
