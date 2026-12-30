"""Zentrale Konstanten. Zeiträume, Stichtage und Pfade werden NUR hier geändert.

Wer einen Wert ändert, macht das per Pull Request, damit alle drei Teile
mit demselben Stand rechnen.
"""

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

# --- Stichprobe -------------------------------------------------------------
# Gemeinsam festgelegt am 10.11.2026, Ende am 13.11.2026 auf September 2026 verlängert.
# Daten vor SAMPLE_START dienen nur als Vorlauf für gleitende Kennzahlen (NVT, S2F),
# sie fließen nicht in die Analyse ein.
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
# Stichtag für die Handrechnung des NVT Signals (checks/nvt_<Datum>.csv)
NVT_CHECK_DATE = pd.Timestamp("2020-12-31")

# --- Methoden in den Abbildungen ------------------------------------------------
# Spalte des Fair Values im Panel -> Titel. Einzige Liste der Methoden: Eine neue Zeile hier
# ergänzt das Diagramm in overview.pdf und deviation.pdf (F13, F17).
METHODS = {
    "fv_nvt": "NVT",
    "fv_velocity": "Velocity",
    "fv_metcalfe": "Metcalfe",
    "fv_mvrv": "MVRV",
}

# --- Ereignisse -------------------------------------------------------------
HALVINGS = [
    pd.Timestamp("2012-11-28"),
    pd.Timestamp("2016-07-09"),
    pd.Timestamp("2020-05-11"),
    pd.Timestamp("2024-04-20"),
]
ETF_START = pd.Timestamp("2024-01-11")  # Handelsstart der US-Spot-ETFs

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
    "TxCnt",  # Anzahl Transaktionen
    "IssTotNtv",  # neu geschürfte BTC pro Tag (Flow für Stock-to-Flow)
    "HashRate",  # Hashrate
]
# Rohdaten werden über die ganze verfügbare Historie geladen, die Stichprobe wählt 02_build_panel.
DOWNLOAD_START = pd.Timestamp("2009-01-03")

# blockchain.com Charts API (frei): geschätztes On-chain-Transaktionsvolumen in USD (für NVT)
BLOCKCHAIN_COM_CHARTS = ["estimated-transaction-volume-usd"]
