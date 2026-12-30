"""Bewertungskennzahlen (Realized Cap, NVT, Velocity, Stock-to-Flow, Metcalfe) und Fair Values.

Nummern in Klammern (K1, F3, ...) verweisen auf das Annahmen-Dokument.
"""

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


def stock_to_flow_planb(
    supply: pd.Series, monthly_issuance: pd.Series, lost_coins: float
) -> pd.Series:
    """Stock-to-Flow nach PlanB (2019), Monatswerte (F19).

    (Bestand am Monatsende - verlorene BTC) / (im Monat neu geschürfte BTC x 12)
    """
    return (supply - lost_coins) / (monthly_issuance * 12)


def s2f_fair_value(sf: pd.Series, a: float, b: float) -> pd.Series:
    """Fair Value aus ln(MC) = a + b ln(SF): exp(a) x SF^b in USD (F19)."""
    return np.exp(a) * sf**b


def metcalfe_value(active_addresses: pd.Series, window: int = 30) -> pd.Series:
    """Metcalfe-Wert n², n = gleitender Mittelwert der aktiven Adressen (K4, F18).

    Erst mitteln, dann quadrieren. Das Mittel glättet das Wochenendmuster (weniger aktive Adressen).
    window = 1 ergibt die ungeglättete Variante für den Robustheitstest.
    """
    return _rolling_daily_mean(active_addresses.astype(float), window, None) ** 2


def realized_cap(market_cap: pd.Series, mvrv: pd.Series) -> pd.Series:
    """Realized Cap aus Marktkapitalisierung und MVRV (= Marktkapitalisierung / Realized Cap)."""
    return market_cap / mvrv


def geometric_mean(series: pd.Series) -> float:
    """Geometrisches Mittel exp(Mittelwert von ln x), Normalwert einer Kennzahl (F3).

    Fehlende oder nicht-positive Werte sind ein Fehler und werden nicht stillschweigend ausgelassen.
    """
    if not (series > 0).all():
        raise ValueError(f"{series.name}: geometrisches Mittel braucht lauter positive Werte")
    return float(np.exp(np.log(series).mean()))


def normal_values(monthly: pd.DataFrame) -> pd.Series:
    """Normales NVT Signal (K1), normale Velocity (K3) und c = MC / n² (K4).

    Geometrische Mittel über die Monatswerte der Stichprobe (F3). Dadurch ist der Mittelwert
    von ln(MC / FV) über dieselben Monate null.
    """
    return pd.Series(
        {
            "nvt": geometric_mean(monthly["nvt"]),
            "velocity_1y": geometric_mean(monthly["velocity_1y"]),
            "c": geometric_mean((monthly["CapMrktCurUSD"] / monthly["metcalfe"]).rename("c")),
        }
    )


def fair_values(
    panel: pd.DataFrame,
    normal: pd.Series,
    nvt_window: int = 90,
    nvt_min_days: int | None = None,
    velocity_window: int = 365,
    velocity_min_days: int | None = None,
) -> pd.DataFrame:
    """Fair Values der Marktkapitalisierung in USD, `normal` kommt aus normal_values() (F3).

    fv_nvt      = gleitendes Tagesmittel des Transaktionsvolumens x normales NVT Signal (K1)
    fv_velocity = Jahresvolumen / normale Velocity (K3)
    fv_metcalfe = c x n² (K4)
    fv_mvrv     = Realized Cap (K5)

    Erwartet Tagesdaten mit Vorlauf vor der Stichprobe, zugeschnitten wird erst danach.
    """
    volume = panel["TxVolUSD"]
    annual_volume = _rolling_daily_mean(volume, velocity_window, velocity_min_days) * 365
    return pd.DataFrame(
        {
            "fv_nvt": _rolling_daily_mean(volume, nvt_window, nvt_min_days) * normal["nvt"],
            "fv_velocity": annual_volume / normal["velocity_1y"],
            "fv_metcalfe": normal["c"] * panel["metcalfe"],
            "fv_mvrv": panel["CapRealUSD"],
        }
    )


def log(series: pd.Series) -> pd.Series:
    """Natürlicher Logarithmus, nicht-positive Werte werden zu NaN."""
    return np.log(series.where(series > 0))
