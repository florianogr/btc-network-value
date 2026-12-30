"""Kriterium 3, zweiter Teil: Sagen die Kennzahlen den Marktwert voraus (T4)?

Ausgaben: output/tables/prediction.tex, prediction_horizons.tex, prediction_false_alarms.tex und
output/figures/forecast_errors.pdf (F13).
"""

import numpy as np
import pandas as pd

from nvm import config, data, econometrics, plotting


def load_series() -> tuple[pd.Series, pd.DataFrame, dict[str, pd.DataFrame]]:
    """ln MC, die Regressoren je Reihe und die Vergleichsmodelle (F28, F29)."""
    panel = data.load_panel("monthly")
    ln_mc = np.log(panel["CapMrktCurUSD"])
    clock = np.log((panel.index - config.GENESIS_DATE).days.to_series(index=panel.index))
    series = {name: ln_mc - np.log(panel[col]) for col, name in config.TEST_SERIES.items()}
    series |= {config.CLOCK: clock, "ln MC": ln_mc}
    benchmarks = {
        "Historical mean": pd.DataFrame(index=panel.index),
        "Momentum": panel[["momentum"]],
        "Clock": clock.to_frame("clock"),
    }
    return ln_mc, pd.DataFrame(series), benchmarks


def prediction_rows(
    ln_mc: pd.Series, series: pd.DataFrame, benchmarks: dict[str, pd.DataFrame], horizon: int
) -> dict[str, dict]:
    """OOS-R² und p-Wert je Vergleich, dazu das Ergebnis aus den ersten beiden Vergleichen."""
    rows = {}
    for name in series:
        row, criterion = {}, []
        for label, benchmark in benchmarks.items():
            if name == config.CLOCK and label == "Clock":
                row |= {(label, "R² (%)"): "--", (label, "p"): "--"}
                continue
            res = econometrics.compare_forecasts(
                ln_mc,
                benchmark,
                series[name],
                horizon,
                econometrics.first_origin(ln_mc.index, config.OOS_START),
            )
            row[label, "R² (%)"] = f"{100 * res['r2']:z.1f}"
            row[label, "p"] = plotting.format_p(res["p"])
            if label != "Clock":
                criterion.append(res)
        passed = econometrics.prediction_passed(criterion, config.SIGNIFICANCE)
        row["Criterion", "met"] = "yes" if passed else "no"
        rows[name] = row
    return rows


def to_table(rows: dict) -> pd.DataFrame:
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def forecast_errors(ln_mc: pd.Series, series: pd.DataFrame, benchmarks: dict[str, pd.DataFrame]):
    """Kumulierte Fehler² des historischen Mittelwerts minus Fehler² des Modells (F13)."""

    def cumulative(name: str) -> pd.Series:
        errors = econometrics.compare_forecasts(
            ln_mc,
            benchmarks["Historical mean"],
            series[name],
            config.FORECAST_HORIZONS[0],
            econometrics.first_origin(ln_mc.index, config.OOS_START),
        )["errors"]
        return (errors["without"] ** 2 - errors["with"] ** 2).cumsum()

    methods = [config.METHODS[col] for col in config.COINTEGRATION_METHODS]
    clock = cumulative(config.CLOCK)
    fig, axes = plotting.panel_grid(methods, year_step=2)
    for ax, name in zip(axes, methods, strict=True):
        ax.axhline(0, color="black", linewidth=0.8, linestyle=":", label="Zero: equal errors")
        ax.plot(clock.index, clock, "--", color="#777777", linewidth=1.0, label="Clock")
        line = cumulative(name)
        ax.plot(line.index, line, "-", color="black", linewidth=1.3, label="Metric")
    axes[0].set_xlim(clock.index[0], clock.index[-1])
    fig.supylabel("Cumulative gain over historical mean", fontsize=10)
    plotting.shared_legend(fig, axes)
    return fig


def false_alarms(simulations: int, metrics: list[str], horizons: tuple[int, ...]) -> pd.DataFrame:
    """Anteil künstlicher Reihen in %, in denen eine Kennzahl ohne Bezug zur MC besteht (F29)."""
    panel = data.load_panel("monthly")
    # Das Momentum für 2012 braucht die Monatswerte von 2011, sie stehen im S2F-Panel
    lead = pd.date_range(end=panel.index[0], periods=config.MOMENTUM_MONTHS + 1, freq="ME")
    ln_mc = np.log(data.load_panel("s2f")["CapMrktCurUSD"].loc[lead[0] :])
    clock = np.log((ln_mc.index - config.GENESIS_DATE).days.to_series(index=ln_mc.index))
    start = panel.index.get_loc(econometrics.first_origin(panel.index, config.OOS_START))
    growth = econometrics.growth_paths(
        ln_mc.loc[lead[-2] :],
        clock.loc[lead[-2] :],
    )
    rows = {}
    for variant in growth:
        paths = econometrics.simulate_ln_mc(
            ln_mc, growth[variant], simulations, config.FALSE_ALARM_SEED
        )
        for col in metrics:
            rows[variant.capitalize(), config.METHODS[col]] = {
                f"{h} month{'s' if h > 1 else ''}": 100
                * econometrics.batch_prediction_passed(
                    paths,
                    np.log(panel[col].to_numpy()),
                    config.MOMENTUM_MONTHS,
                    h,
                    start,
                    config.SIGNIFICANCE,
                ).mean()
                for h in horizons
            }
    return pd.DataFrame.from_dict(rows, orient="index")


def main() -> None:
    ln_mc, series, benchmarks = load_series()
    main_horizon, *long_horizons = config.FORECAST_HORIZONS
    plotting.save_table(
        to_table(prediction_rows(ln_mc, series, benchmarks, main_horizon)),
        "prediction",
        column_format="lrrrrrrl",
        multicolumn_format="c",
    )

    methods = [config.METHODS[col] for col in config.COINTEGRATION_METHODS]
    grouped = {}
    for horizon in long_horizons:
        rows = prediction_rows(ln_mc, series[[*methods, config.CLOCK]], benchmarks, horizon)
        grouped |= {(f"{horizon} months", name): row for name, row in rows.items()}
    plotting.save_table(
        to_table(grouped),
        "prediction_horizons",
        column_format="llrrrrrrl",
        multicolumn_format="c",
        multirow=False,
    )
    alarms = false_alarms(
        config.FALSE_ALARM_SERIES, config.FALSE_ALARM_METRICS, config.FORECAST_HORIZONS
    )
    alarms.index.names = ["Growth", "Metric"]
    alarms.columns = pd.MultiIndex.from_product([["Passed (%)"], alarms.columns])
    plotting.save_table(
        alarms,
        "prediction_false_alarms",
        float_format="%.1f",
        column_format="llrrrr",
        multicolumn_format="c",
        multirow=False,
    )
    plotting.save_figure(forecast_errors(ln_mc, series, benchmarks), "forecast_errors")


if __name__ == "__main__":
    main()
