"""Tests für die Ausgabe von Abbildungen und Tabellen."""

import matplotlib.pyplot as plt
import pandas as pd

from nvm import config, plotting


def test_pdf_has_no_creation_date(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "FIGURES_DIR", tmp_path)
    fig, ax = plt.subplots()
    ax.plot([0, 1])
    plotting.save_figure(fig, "test")
    assert b"CreationDate" not in (tmp_path / "test.pdf").read_bytes()


def test_table_escapes_special_characters(tmp_path, monkeypatch):
    """Ein unmaskiertes % kommentiert in LaTeX den Rest der Zeile aus, < wird zu ¡."""
    monkeypatch.setattr(config, "TABLES_DIR", tmp_path)
    plotting.save_table(pd.DataFrame({"5% crit.": [1.0]}, index=["r <= 0"]), "test")
    tex = (tmp_path / "test.tex").read_text()
    assert r"5\% crit." in tex
    assert r"r $\leq$ 0" in tex


def test_panel_grid_with_five_methods():
    """Fünf Methoden: fünf Achsen, die untersten je Spalte zeigen die Jahre."""
    fig, axes = plotting.panel_grid(list("ABCDE"))
    assert len(fig.axes) == len(axes) == 5
    shown = [ax.xaxis.get_tick_params()["labelbottom"] for ax in axes]
    assert shown == [False, False, False, True, True]
    plt.close(fig)
