"""Baut aus den Rohdaten panel_daily.parquet und panel_monthly.parquet.

Schreibt außerdem checks/nvt_<Datum>.csv zum Nachrechnen des NVT Signals von Hand.
Nummern in Klammern (K1, F3, ...) verweisen auf das Annahmen-Dokument.
"""

import pandas as pd

from nvm import config, data, metrics


def to_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """Monatswerte: letzter Tag des Monats (Bestandsgrößen)."""
    return daily.resample("ME").last()


def build() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Berechnet Tagespanel, Monatspanel und die Normalwerte der Fair Values (F3)."""
    raw = data.load_raw("coinmetrics_btc_daily").apply(pd.to_numeric, errors="coerce")
    # Metadaten-Spalten des API-Clients, in der Community-Version immer leer
    raw = raw.drop(columns=["SplyCur-status", "SplyCur-status-time"])
    tx_volume = data.load_raw("blockchain_com_estimated-transaction-volume-usd").iloc[:, 0]

    # Lückenloser Tagesindex: fehlende Tage werden zu NaN-Zeilen, damit gleitende Fenster
    # Kalendertage zählen.
    days = pd.date_range(raw.index.min(), raw.index.max(), freq="D", name="time")
    panel = raw.reindex(days).join(tx_volume.rename("TxVolUSD"), how="left")

    # Kennzahlen auf der ganzen Historie berechnen, erst danach auf die Stichprobe zuschneiden.
    # So liefern die Tage vor SAMPLE_START den Vorlauf
    # (Metcalfe: 30 Tage, NVT: 90 Tage, Velocity und S2F: 365 Tage).
    panel["CapRealUSD"] = metrics.realized_cap(panel["CapMrktCurUSD"], panel["CapMVRVCur"])
    panel["nvt"] = metrics.nvt(
        panel["CapMrktCurUSD"], panel["TxVolUSD"], config.NVT_WINDOW, config.NVT_MIN_DAYS
    )
    panel["velocity_1y"] = metrics.velocity(
        panel["CapMrktCurUSD"],
        panel["TxVolUSD"],
        config.VELOCITY_WINDOW,
        config.VELOCITY_MIN_DAYS,
    )
    panel["sf"] = metrics.stock_to_flow(panel["SplyCur"])
    panel["metcalfe"] = metrics.metcalfe_value(panel["AdrActCnt"], config.ADDRESS_WINDOW)
    # Ungeglättete Variante für den Robustheitstest (F18)
    panel["metcalfe_daily"] = metrics.metcalfe_value(panel["AdrActCnt"], window=1)

    # Normalwerte aus den Monatswerten der Stichprobe (F3), dieselben Konstanten für beide Panels
    normal = metrics.normal_values(to_monthly(panel.loc[config.SAMPLE_START : config.SAMPLE_END]))
    panel = panel.join(
        metrics.fair_values(
            panel,
            normal,
            config.NVT_WINDOW,
            config.NVT_MIN_DAYS,
            config.VELOCITY_WINDOW,
            config.VELOCITY_MIN_DAYS,
        )
    )

    panel = panel.loc[config.SAMPLE_START : config.SAMPLE_END]
    missing = panel.drop(columns="TxVolUSD").isna().sum()
    if missing.any():
        raise SystemExit(f"Fehlende Werte in der Stichprobe:\n{missing[missing > 0]}")

    return panel, to_monthly(panel), normal


def main() -> None:
    panel, monthly, normal = build()

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(config.PANEL_DAILY)
    monthly.to_parquet(config.PANEL_MONTHLY)

    # Eingangsdaten des NVT Signals am Stichtag, zum Nachrechnen von Hand (K1)
    window = panel.loc[: config.NVT_CHECK_DATE, ["CapMrktCurUSD", "TxVolUSD"]]
    config.CHECKS_DIR.mkdir(parents=True, exist_ok=True)
    window.tail(config.NVT_WINDOW).to_csv(
        config.CHECKS_DIR / f"nvt_{config.NVT_CHECK_DATE:%Y-%m-%d}.csv", index_label="date"
    )

    print(f"Panel: {panel.shape[0]} Tage, {panel.shape[1]} Spalten")
    print(
        f"Normalwerte: NVT Signal {normal['nvt']:.4f}, "
        f"Velocity {normal['velocity_1y']:.4f}, c {normal['c']:.6f}"
    )


if __name__ == "__main__":
    main()
