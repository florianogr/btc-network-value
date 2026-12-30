# btc-network-value

Seminararbeit: Netzwerkwert-Modelle für Bitcoin (NVT, Metcalfe, Stock-to-Flow, Kointegration/VECM).

## Einrichten (einmalig)

Voraussetzung: [uv](https://docs.astral.sh/uv/getting-started/installation/) und Git.

```bash
git clone https://github.com/florianogr/btc-network-value.git
cd btc-network-value
uv sync                          # identische Umgebung aus uv.lock
uv run nbstripout --install      # Notebook-Ausgaben vor jedem Commit löschen
cp .env.example .env             # API-Keys eintragen, .env nie committen
```

## Alles reproduzieren

```bash
uv run python scripts/run_all.py
```

Erzeugt aus dem eingefrorenen Datenstand in `data/raw/2026-11-03/` das Panel in
`data/processed/` sowie alle Abbildungen (`output/figures/*.pdf`) und Tabellen
(`output/tables/*.tex`). `scripts/01_download.py` läuft nur einmal beim Einfrieren
des Datenstands und ist nicht Teil von `run_all.py`.

## Struktur

```
data/raw/<datum>/        eingefrorener Datenstand, nie bearbeiten (Herkunft in SOURCES.md)
data/processed/          panel_daily, panel_monthly, panel_s2f (.parquet, wird erzeugt)
src/nvm/config.py        Zeiträume, Halving-Daten, Snapshot-Datum, Methoden (METHODS)
src/nvm/data.py          Download + Laden
src/nvm/metrics.py       Realized Cap, NVT, Velocity, SF, Metcalfe, Fair Values, Vergleichsreihen, Momentum, Fit
src/nvm/econometrics.py  Einheitswurzeln, Kointegration, Granger (Toda-Yamamoto), VECM, Bounds-Test, Prognosen,
                         S2F-Schätzung und Bruchtest
src/nvm/simulation.py    künstliche Reihen für ln MC, gemeinsam für beide Kontrollrechnungen
src/nvm/plotting.py      einheitlicher Abbildungsstil (Graustufen-PDF, LaTeX-Tabellen)
scripts/                 01_download, 02_build_panel,
                         03_long_run (Fit, Einheitswurzeln, Kointegration mit Kontrollrechnung, Robustheit Metcalfe),
                         04_prediction (Prognosen, OOS-R², Clark-West, Kontrollrechnung),
                         05_s2f (Nachbau, Placebo, Strukturbruch), 06_figures (Marktwert und Fair Values),
                         07_dynamics (wer folgt wem: Granger, VECM, Bounds-Test),
                         08_results (Ergebnistabelle für Abschnitt 3.1), run_all,
                         Daten_Test (zeigt die Panels im Browser, nur zum Anschauen, nicht in run_all)
notebooks/               nur zum Ausprobieren, Dateiname mit Initialen beginnen (z. B. fo_nvt.ipynb)
tests/                   pytest-Tests der Kennzahlen, Fair Values, Stock-to-Flow-, Kointegrations- und Granger-Tests, Prognosen, Ergebnistabelle, Ausgaben
checks/                  Daten zum Nachrechnen in Excel (wird erzeugt, Semikolon und Dezimalkomma):
                         nvt_2020-12-31.csv, panel_monthly.csv (MC, Fair Values und Vergleichsreihen, 177 Monate)
notes/                   Ergebnisnotizen auf Englisch, eine je Arbeitsschritt
output/                  figures/ und tables/ für Overleaf
```

Tabellen zur Absicherung in `output/tables/`:

- `cointegration_false_alarms.tex`: Wie oft besteht ein Fair Value ohne Bezug zur MC Kriterium 2 (F31)?
- `metcalfe_robustness.tex`: Metcalfe mit Tageswerten der Adressen und mit geschätztem Exponenten (F18, F32)

## Regeln

- **Ein Datenstand.** Analysen lesen nur aus `data/processed/` über `nvm.data.load_panel()`.
  Das Panel ist der Master-Datensatz (01.01.2012 – 30.09.2026, ohne fehlende Werte):

  ```python
  from nvm import data
  panel = data.load_panel("monthly")   # 177 Monate; "daily" für 5.387 Tage
  ```

  Nur für Stock-to-Flow gibt es zusätzlich `data.load_panel("s2f")`: 195 Monate ab Juli 2010.
- **Konstanten nur in `src/nvm/config.py`.** Stichprobe, OOS-Start, Halvings.
- **Notebooks zum Ausprobieren, Skripte für Ergebnisse.** Was in die Arbeit kommt, erzeugt `run_all.py`.
- **Direkt auf `main`.** Vor jedem Commit müssen ruff, pytest und `run_all.py` fehlerfrei laufen.
- **Output im Paper-Format.** Abbildungen über `plotting.save_figure()`, Tabellen über
  `plotting.save_table()`. Keine Zahlen von Hand abtippen.
- **Beschriftungen auf Englisch.** Gilt für alle Abbildungen und Tabellen. Linien müssen in Graustufen
  unterscheidbar sein (durchgezogen, gestrichelt, Linienbreite).
- **Methoden nur in `config.METHODS`.** `06_figures.py` zeichnet daraus `overview.pdf` (Marktkapitalisierung
  und Fair Value) und `deviation.pdf` (ln(MC/FV)), je Methode ein Diagramm.
  Vergleichsreihen für die Tests stehen getrennt davon in `config.COMPARISONS`.
- **`results.tex` rechnet selbst.** `08_results.py` nutzt dieselben Funktionen wie die Einzeltabellen, pytest
  prüft, dass die Werte übereinstimmen. Vorher `run_all.py` laufen lassen.
- **Geheimnisse in `.env`.** Wird über `python-dotenv` geladen.

## Arbeitsablauf

```bash
git switch main && git pull
# ... arbeiten ...
uv run ruff check . && uv run pytest && uv run python scripts/run_all.py
git add -A && git commit -m "NVT: Granger-Tests"
git push
```

Neues Paket: `uv add <paket>`, dann `pyproject.toml` und `uv.lock` mitcommitten.

## Overleaf

Dateien aus `output/figures/` und `output/tables/` hochladen, sobald Ergebnisse feststehen.
Die Dateinamen bleiben stabil, bei Änderungen also nur ersetzen.

```latex
\usepackage{adjustbox}   % in der Präambel

\includegraphics{figures/forecast_errors.pdf}

\begin{adjustbox}{max width=\textwidth}\small\input{tables/prediction.tex}\end{adjustbox}
```

Jede Tabelle so einbinden. `adjustbox` verkleinert nur Tabellen, die breiter als der Text sind.

## Termine

| Meilenstein | Datum |
|---|---|
| Ergebnisse festhalten | 08.01.2027 |
| Rohfassung | 13.01.2027 |
| Abgabe | 20.01.2027 |
