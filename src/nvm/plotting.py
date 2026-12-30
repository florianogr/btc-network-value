"""Einheitlicher Abbildungsstil: Vektor-PDF in Graustufen, Tabellen als LaTeX."""

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from nvm import config

GRAYS = ["#000000", "#555555", "#999999", "#cccccc"]
LINESTYLES = ["-", "--", ":", "-."]


def set_style() -> None:
    mpl.rcParams.update(
        {
            "figure.figsize": (6.0, 3.5),
            "font.family": "serif",
            "font.size": 10,
            "axes.prop_cycle": mpl.cycler(color=GRAYS) + mpl.cycler(linestyle=LINESTYLES),
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": "#e0e0e0",
            "grid.linewidth": 0.5,
            "lines.linewidth": 1.0,
            "legend.frameon": False,
            "savefig.bbox": "tight",
            "pdf.fonttype": 42,
        }
    )


def mark_events(
    ax, halvings: bool = True, etf: bool = True, halving_label: str | None = None
) -> None:
    """Zeichnet Halvings und ETF-Start als senkrechte Linien ein.

    Mit `halving_label` erscheinen die Halvings einmal in der Legende.
    """
    if halvings:
        for i, d in enumerate(config.HALVINGS):
            label = halving_label if i == 0 else None
            ax.axvline(d, color="#777777", linewidth=0.6, linestyle=":", label=label)
    if etf:
        ax.axvline(config.ETF_START, color="#000000", linewidth=0.6, linestyle="--")


def mark_fit_end(ax, date: pd.Timestamp) -> None:
    """Senkrechte Linie am Ende der Schätzung, danach bleiben die Parameter fest."""
    ax.axvline(
        date,
        color="#555555",
        linewidth=0.8,
        linestyle="-.",
        label=f"End of estimation ({date:%m/%Y})",
    )


def shared_legend(fig, axes, ncols: int = 3) -> None:
    """Eine Legende unter der Abbildung, jede Beschriftung aus allen Diagrammen nur einmal."""
    entries = {}
    for ax in axes:
        for handle, label in zip(*ax.get_legend_handles_labels(), strict=True):
            entries.setdefault(label, handle)
    fig.legend(entries.values(), entries.keys(), loc="outside lower center", ncols=ncols)


def panel_grid(titles: list[str], ncols: int = 2, year_step: int = 4):
    """Kleine Diagramme mit gemeinsamen Achsen, eines je Titel. Gibt Figure und Achsen zurück.

    Bei ungerader Anzahl bleibt das letzte Feld leer, das Diagramm darüber zeigt dann die Jahre.
    """
    nrows = -(-len(titles) // ncols)
    fig, grid = plt.subplots(
        nrows,
        ncols,
        figsize=(6.0, 0.6 + 2.0 * nrows),
        sharex=True,
        sharey=True,
        squeeze=False,
        layout="constrained",
    )
    axes = list(grid.flat)
    for ax in axes[len(titles) :]:
        ax.remove()
    axes = axes[: len(titles)]
    for i, (ax, title) in enumerate(zip(axes, titles, strict=True)):
        ax.set_title(title, fontsize=10)
        ax.xaxis.set_major_locator(mdates.YearLocator(year_step))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.tick_params(labelbottom=i + ncols >= len(titles))
    return fig, axes


def save_figure(fig, name: str) -> None:
    """Speichert nach output/figures/<name>.pdf. Dateiname bleibt stabil für Overleaf.

    Ohne Erstellungsdatum, damit sich die Datei in Git nur bei echten Änderungen ändert.
    """
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES_DIR / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def format_p(p: float, lower: float = 0.001, upper: float = 1.0) -> str:
    """p-Wert für Tabellen. `lower` und `upper` sind die Grenzen, ab denen "<" oder ">" steht."""
    if p < lower or (p == lower and lower >= 0.01):
        return f"<{lower:g}"
    if p >= upper:
        return f">{upper:.2f}"
    return f"{p:.3f}"


def save_table(df: pd.DataFrame, name: str, float_format: str = "%.3f", **kwargs) -> None:
    """Speichert nach output/tables/<name>.tex. Sonderzeichen wie % und <= werden LaTeX-tauglich."""
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    kwargs.setdefault("escape", True)
    tex = df.to_latex(float_format=float_format, **kwargs)
    # "<" und ">" erscheinen in der LaTeX-Standardkodierung im Text als "¡" und "¿"
    tex = (
        tex.replace("<=", r"$\leq$").replace("<", "$<$").replace(">", "$>$").replace("R²", "$R^2$")
    )
    (config.TABLES_DIR / f"{name}.tex").write_text(tex, encoding="utf-8")


set_style()
