"""Zentrale Konstanten. Zeiträume, Stichtage und Pfade werden NUR hier geändert.

Alle Skripte lesen die Werte von hier und rechnen dadurch mit demselben Stand.
Nummern in Klammern (K1, F3, ...) verweisen auf das Annahmen-Dokument.
"""

import os
from pathlib import Path

import pandas as pd

# --- Pfade -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURES_DIR = ROOT / "output" / "figures"
TABLES_DIR = ROOT / "output" / "tables"
CHECKS_DIR = ROOT / "checks"

# --- Datenstand --------------------------------------------------------------
# Eingefrorener Download. Ordner data/raw/<SNAPSHOT_DATE>/ wird nie bearbeitet.
SNAPSHOT_DATE = "2026-11-03"
SNAPSHOT_DIR = RAW_DIR / SNAPSHOT_DATE

PANEL_DAILY = PROCESSED_DIR / "panel_daily.parquet"
PANEL_MONTHLY = PROCESSED_DIR / "panel_monthly.parquet"
PANEL_S2F = PROCESSED_DIR / "panel_s2f.parquet"

# --- Stichprobe -------------------------------------------------------------
# Gemeinsam festgelegt am 10.11.2026, Ende am 13.11.2026 auf September 2026 verlängert.
# Daten vor SAMPLE_START dienen nur als Vorlauf für gleitende Kennzahlen (NVT, S2F),
# sie fließen nicht in die Analyse ein. Ausnahme ist Stock-to-Flow (S2F_START).
SAMPLE_START = pd.Timestamp("2012-01-01")
SAMPLE_END = pd.Timestamp("2026-09-30")  # letzter vollständiger Monat
OOS_START = pd.Timestamp("2020-01-01")  # Beginn der Out-of-sample-Phase

# --- Kennzahlen ---------------------------------------------------------------
# NVT Signal (Kalichkin 2018): Market Cap / gleitender Mittelwert des Transaktionsvolumens.
# Fehlen einzelne Tage, wird über die vorhandenen gemittelt, solange genug Tage da sind.
NVT_WINDOW = 90  # Hauptvariante
NVT_MIN_DAYS = 81  # 90 % des Fensters
# Velocity (Quantitätstheorie): Jahresvolumen / Market Cap, Jahresvolumen = 365-Tage-Mittel x 365
VELOCITY_WINDOW = 365
VELOCITY_MIN_DAYS = 330  # 90 % des Fensters
# Metcalfe: gleitender Mittelwert der aktiven Adressen, glättet das Wochenendmuster (F18)
ADDRESS_WINDOW = 30
# Placebo: gleitender Mittelwert der Marktkapitalisierung selbst (F24)
PLACEBO_WINDOW = 365
PLACEBO_MIN_DAYS = 330  # 90 % des Fensters
# Stichtag für die Handrechnung des NVT Signals (checks/nvt_<Datum>.csv)
NVT_CHECK_DATE = pd.Timestamp("2020-12-31")

# --- Stock-to-Flow nach PlanB (2019) ---------------------------------------------
S2F_START = pd.Timestamp("2010-07-01")  # erster Monat mit Preisdaten (F11)
S2F_FIT_END = pd.Timestamp("2019-02-28")  # Ende der Schätzung wie bei PlanB (F19)
S2F_LOST_COINS = 1_000_000  # Abzug vom Bestand für verlorene BTC (F19)
S2F_HAC_LAGS = 12  # Newey-West-Lags in Monaten (F19)
# Placebo und Strukturbruch (F20, F21)
GENESIS_DATE = pd.Timestamp("2009-01-03")  # erster Block, Nullpunkt für ln(Tage)
S2F_SIMULATIONS = 2_000  # simulierte Reihen ohne Bruch
S2F_PERSISTENCE = (0.95, 0.98)  # vorgegebene AR(1)-Koeffizienten zum Vergleich
S2F_PERSISTENCE_SIMULATIONS = 10_000
S2F_SEED = 20190228  # fester Seed, damit der p-Wert reproduzierbar ist
# Veröffentlichte Werte zum Vergleich in s2f_replication.tex
PLANB_2019 = {
    "start": pd.Timestamp("2009-12-01"),
    "end": pd.Timestamp("2019-02-28"),
    "months": 111,
    "constant": 14.6,
    "exponent": 3.3,
    "r2": 0.95,
}

# --- Methoden in den Abbildungen ------------------------------------------------
# Spalte des Fair Values im Panel -> Titel. Einzige Liste der Methoden: Eine neue Zeile hier
# ergänzt das Diagramm in overview.pdf und deviation.pdf (F13, F17).
METHODS = {
    "fv_nvt": "NVT",
    "fv_velocity": "Velocity",
    "fv_metcalfe": "Metcalfe",
    "fv_mvrv": "MVRV",
    "fv_s2f": "Stock-to-Flow",
}
# Methoden, deren Schätzung vor dem Ende der Stichprobe aufhört: senkrechte Linie im Diagramm
METHODS_FIT_END = {"fv_s2f": S2F_FIT_END}

# Vergleichsreihen für die Tests, keine Methoden: erscheinen nicht in den Abbildungen (F8, F24)
COMPARISONS = {
    "fv_placebo": "Placebo (365-day mean of MC)",
    "fv_nvt_btc": "NVT (BTC volume)",
    "fv_velocity_btc": "Velocity (BTC volume)",
}

# --- Fit und Kointegration ----------------------------------------------------
MAX_LAGS = 12  # höchste Lag-Zahl in Monaten, Auswahl nach AIC (F22)
SIGNIFICANCE = 0.05  # Testniveau (F5)
MIN_TESTS_PASSED = 2  # so viele der drei Tests müssen bestanden sein (F5)
# Stock-to-Flow fehlt hier, seine Schätzung ist in 05_s2f.py getestet
COINTEGRATION_METHODS = ["fv_nvt", "fv_velocity", "fv_metcalfe", "fv_mvrv"]
# Alle Reihen in den Tests: die vier Methoden und die Vergleichsreihen, Spalte -> Titel
TEST_SERIES = {col: METHODS[col] for col in COINTEGRATION_METHODS} | COMPARISONS
# Reihen der Kontrollrechnung zu Kriterium 2 (F31), künstliche Reihen wie in F29
COINTEGRATION_FALSE_ALARM_SERIES = [*COINTEGRATION_METHODS, "fv_placebo"]
# Prozesse für die Kontrollrechnung, zwei Kerne bleiben frei. Ohne Einfluss auf die Ergebnisse
WORKERS = max(1, (os.cpu_count() or 1) - 2)
# Metcalfe mit geschätztem Exponenten (F32)
METCALFE_HAC_LAGS = 12  # Newey-West-Lags in Monaten

# --- Wer folgt wem (Kriterium 3) ------------------------------------------------
EXTRA_LAGS = 1  # zusätzliche, nicht getestete Lags nach Toda-Yamamoto (F25)
BOOTSTRAP_DRAWS = 10_000  # Ziehungen im Wild Bootstrap (F25, F26)
BOOTSTRAP_SEED = 20260930  # fester Seed, damit die p-Werte reproduzierbar sind
# Bounds-Test: 5-%-Grenzen für einen Regressor und freie Konstante, Fall 3 (F27).
# statsmodels zählt ln MC als Regressor mit und nimmt deshalb die Grenzen für zwei.
BOUNDS_LOWER = 4.94
BOUNDS_UPPER = 5.73

# --- Prognosen (Kriterium 3) ------------------------------------------------------
# Erste Prognose am letzten Monatsende vor OOS_START
MOMENTUM_MONTHS = 12  # ln MC minus ln MC vor 12 Monaten (F28)
FORECAST_HORIZONS = (1, 3, 6, 12)  # Monate, Hauptergebnis ist der erste Wert (F6)
CLOCK = "Clock (ln days since 01/2009)"  # Tage seit GENESIS_DATE (F29)
# Kontrollrechnung: Wie oft besteht eine Kennzahl ohne Bezug zur MC (F29, F31)?
FALSE_ALARM_SERIES = 1_000  # künstliche Reihen je Wachstumsvariante
FALSE_ALARM_SEED = 20191231  # fester Seed, damit die Anteile reproduzierbar sind
FALSE_ALARM_METRICS = ["fv_nvt", "fv_metcalfe"]

# --- Ergebnistabelle -------------------------------------------------------------
# Zeilen von results.tex: alle Methoden und das Placebo (F30), hier mit kurzem Namen
RESULT_SERIES = METHODS | {"fv_placebo": "Placebo"}

# --- Ereignisse -------------------------------------------------------------
HALVINGS = [
    pd.Timestamp("2012-11-28"),
    pd.Timestamp("2016-07-09"),
    pd.Timestamp("2020-05-11"),
    pd.Timestamp("2024-04-20"),
]

# --- Datenquellen -----------------------------------------------------------
ASSET = "btc"
# Welche Metrik woher kommt, steht in SOURCES.md.
# Coin Metrics Community API (frei). CapRealUSD und TxTfrValAdjUSD sind dort nicht frei:
# Realized Cap = CapMrktCurUSD / CapMVRVCur, Transaktionsvolumen kommt von blockchain.com.
COINMETRICS_METRICS = [
    "PriceUSD",  # Preis
    "CapMrktCurUSD",  # Marktkapitalisierung
    "CapMVRVCur",  # MVRV, daraus Realized Cap
    "AdrActCnt",  # aktive Adressen (für Metcalfe)
    "SplyCur",  # umlaufende Menge (für Stock-to-Flow)
    "TxCnt",  # Anzahl Transaktionen (derzeit nicht verwendet)
    "IssTotNtv",  # neu geschürfte BTC pro Tag (Flow für Stock-to-Flow)
    "HashRate",  # Hashrate (derzeit nicht verwendet)
]
# Rohdaten werden über die ganze verfügbare Historie geladen, die Stichprobe wählt 02_build_panel.
DOWNLOAD_START = pd.Timestamp("2009-01-03")

# blockchain.com Charts API (frei): geschätztes On-chain-Transaktionsvolumen in USD (für NVT)
BLOCKCHAIN_COM_CHARTS = ["estimated-transaction-volume-usd"]
