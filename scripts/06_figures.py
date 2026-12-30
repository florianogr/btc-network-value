"""Marktkapitalisierung und Fair Values je Methode, aus dem Monatspanel.

Ausgaben: output/figures/overview.pdf (F17), output/figures/deviation.pdf (F13).
Die Methoden stehen in config.METHODS. Nummern in Klammern: Annahmen-Dokument.
"""

import numpy as np
import pandas as pd

from nvm import config, data, plotting


def mark_fit_end(ax, col: str) -> None:
    """Markiert das Ende der Schätzung, wenn die Methode eines hat (Stock-to-Flow, F19)."""
    if col in config.METHODS_FIT_END:
        plotting.mark_fit_end(ax, config.METHODS_FIT_END[col])


def overview(panel: pd.DataFrame):
    """Marktkapitalisierung und Fair Value in Mrd. USD, gemeinsame log-Achse (F17)."""
    fig, axes = plotting.panel_grid(list(config.METHODS.values()))
    for ax, col in zip(axes, config.METHODS, strict=True):
        ax.plot(panel.index, panel["CapMrktCurUSD"] / 1e9, "-", color="black", label="Market cap")
        ax.plot(panel.index, panel[col] / 1e9, "--", color="#555555", label="Fair value")
        mark_fit_end(ax, col)
    axes[0].set_yscale("log")
    axes[0].yaxis.set_major_formatter("{x:,g}")
    axes[0].set_xlim(config.SAMPLE_START, config.SAMPLE_END)
    fig.supylabel("USD billion (log scale)", fontsize=10)
    plotting.shared_legend(fig, axes)
    return fig


def deviation(panel: pd.DataFrame):
    """ln(MC/FV) mit Nulllinie, über null liegt der Marktwert über dem Fair Value (F13)."""
    fig, axes = plotting.panel_grid(list(config.METHODS.values()))
    for ax, col in zip(axes, config.METHODS, strict=True):
        ax.axhline(0, color="#555555", linewidth=0.8, linestyle="--", label="Zero: MC = FV")
        ax.plot(
            panel.index,
            np.log(panel["CapMrktCurUSD"] / panel[col]),
            "-",
            color="black",
            label="ln(MC/FV)",
        )
        mark_fit_end(ax, col)
    axes[0].set_xlim(config.SAMPLE_START, config.SAMPLE_END)
    fig.supylabel("ln(MC/FV)", fontsize=10)
    plotting.shared_legend(fig, axes)
    return fig


def main() -> None:
    panel = data.load_panel("monthly")
    plotting.save_figure(overview(panel), "overview")
    plotting.save_figure(deviation(panel), "deviation")


if __name__ == "__main__":
    main()
