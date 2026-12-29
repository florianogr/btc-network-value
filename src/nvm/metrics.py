"""Bewertungskennzahlen: Realized Cap, NVT, Velocity, Stock-to-Flow, Metcalfe."""

import numpy as np
import pandas as pd


def _rolling_daily_mean(series: pd.Series, window: int, min_days: int | None) -> pd.Series:
    """Gleitender Mittelwert über `window` Kalendertage, mind. `min_days` gültige Werte.

    Erwartet einen lückenlosen Tagesindex (fehlende Tage als NaN), weil das Fenster Zeilen zählt.
    """
    if not series.index.to_series().diff().dropna().eq(pd.Timedelta("1D")).all():
        raise ValueError(f"{series.name} braucht einen lückenlosen Tagesindex")
    return series.rolling(window, min_periods=min_days or window).mean()


def nvt(
    market_cap: pd.Series, tx_volume: pd.Series, window: int = 90, min_days: int | None = None
) -> pd.Series:
    """NVT-Signal: Marktkapitalisierung / gleitender Mittelwert des Transaktionsvolumens.

    Der Mittelwert wird über die vorhandenen Tage gebildet, wenn mindestens `min_days` da sind.
    """
    return market_cap / _rolling_daily_mean(tx_volume, window, min_days)


def velocity(
    market_cap: pd.Series, tx_volume: pd.Series, window: int = 365, min_days: int | None = None
) -> pd.Series:
    """Umlaufgeschwindigkeit (Quantitätstheorie MV = PQ): Volumen pro Jahr / Marktkapitalisierung.

    Jahresvolumen = gleitender Tagesmittelwert x 365, damit fehlende Tage nicht als null zählen.
    Bei window = 365 gilt velocity = 365 / nvt mit demselben Fenster.
    """
    return _rolling_daily_mean(tx_volume, window, min_days) * 365 / market_cap


def stock_to_flow(supply: pd.Series, days: int = 365) -> pd.Series:
    """Bestand / jährlich neu geschürfte Menge (Tagesdaten)."""
    flow = supply.diff(days)
    return supply / flow


def metcalfe_value(active_addresses: pd.Series) -> pd.Series:
    """Metcalfe-Wert n² (Skalierungskonstante wird in der Regression geschätzt)."""
    return active_addresses.astype(float) ** 2


def realized_cap(market_cap: pd.Series, mvrv: pd.Series) -> pd.Series:
    """Realized Cap aus Marktkapitalisierung und MVRV (= Marktkapitalisierung / Realized Cap)."""
    return market_cap / mvrv


def log(series: pd.Series) -> pd.Series:
    """Natürlicher Logarithmus, nicht-positive Werte werden zu NaN."""
    return np.log(series.where(series > 0))
