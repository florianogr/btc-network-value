"""Stock-to-Flow nach PlanB (2019): Schätzung, Vergleich mit PlanB und Abbildung (F11, F19).

Ausgaben: output/tables/s2f_replication.tex, output/figures/s2f.pdf.
"""

import matplotlib.pyplot as plt
import pandas as pd

from nvm import config, data, econometrics, plotting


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


def figure(panel: pd.DataFrame):
    """Marktkapitalisierung und Fair Value auf log-Skala, Halvings und Ende der Schätzung."""
    fig, ax = plt.subplots(figsize=(6.0, 4.0), layout="constrained")
    ax.plot(panel.index, panel["CapMrktCurUSD"] / 1e9, "-", color="black", label="Market cap")
    ax.plot(panel.index, panel["fv_s2f"] / 1e9, "--", color="#555555", label="Fair value")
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
    plotting.save_figure(figure(panel), "s2f")
    # TODO: Strukturbruchtests (Halvings, ETF-Start)


if __name__ == "__main__":
    main()
