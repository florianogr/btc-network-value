"""Baut aus den Rohdaten panel_daily.parquet, panel_monthly.parquet und panel_s2f.parquet.

Schreibt außerdem nach checks/, zum Nachrechnen in Excel: nvt_<Datum>.csv (NVT Signal) und
panel_monthly.csv (Marktkapitalisierung, Fair Values und Vergleichsreihen).
Nummern in Klammern (K1, F3, ...) verweisen auf das Annahmen-Dokument.
"""

from typing import NamedTuple

import pandas as pd

from nvm import config, data, econometrics, metrics


class Panels(NamedTuple):
    daily: pd.DataFrame
    monthly: pd.DataFrame
    s2f: pd.DataFrame
    normal: pd.Series  # Normalwerte der Fair Values (F3)
    s2f_params: pd.Series  # a und b der Stock-to-Flow-Regression (F19)


def to_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    """Monatswerte: letzter Tag des Monats (Bestandsgrößen)."""
    return daily.resample("ME").last()


def check_missing(df: pd.DataFrame, name: str) -> None:
    missing = df.isna().sum()
    if missing.any():
        raise SystemExit(f"Fehlende Werte in {name}:\n{missing[missing > 0]}")


def build_s2f(daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Monatswerte für Stock-to-Flow ab Juli 2010 (F11), dazu a und b der Schätzung (F19).

    `daily` ist die ganze Historie, weil das Monatspanel erst 2012 beginnt.
    """
    daily = daily.loc[config.S2F_START : config.SAMPLE_END]
    check_missing(daily[["SplyCur", "IssTotNtv"]], "den Tagesdaten für Stock-to-Flow")
    s2f = to_monthly(daily[["CapMrktCurUSD", "SplyCur", "sf"]])
    s2f["IssMonthNtv"] = daily["IssTotNtv"].resample("ME").sum()
    s2f["sf_planb"] = metrics.stock_to_flow_planb(
        s2f["SplyCur"], s2f["IssMonthNtv"], config.S2F_LOST_COINS
    )
    params = econometrics.fit_s2f(
        s2f["CapMrktCurUSD"], s2f["sf_planb"], config.S2F_FIT_END, config.S2F_HAC_LAGS
    ).params
    s2f["fv_s2f"] = metrics.s2f_fair_value(s2f["sf_planb"], params["a"], params["b"])
    check_missing(s2f, "panel_s2f")
    return s2f, params


def build() -> Panels:
    """Berechnet alle Panels und die geschätzten Konstanten, ohne Dateien zu schreiben."""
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

    # Momentum aus der ganzen Historie, für 2012 braucht es die Monatswerte von 2011 (F28)
    momentum = metrics.momentum(to_monthly(panel)["CapMrktCurUSD"], config.MOMENTUM_MONTHS)

    # Vergleichsreihen, skaliert mit den Monatswerten der Stichprobe wie die Fair Values (F3)
    comparisons = metrics.comparison_series(
        panel,
        config.PLACEBO_WINDOW,
        config.PLACEBO_MIN_DAYS,
        config.NVT_WINDOW,
        config.NVT_MIN_DAYS,
        config.VELOCITY_WINDOW,
        config.VELOCITY_MIN_DAYS,
    )
    in_sample = slice(config.SAMPLE_START, config.SAMPLE_END)
    scale = metrics.scale_factors(
        to_monthly(panel.loc[in_sample, ["CapMrktCurUSD"]])["CapMrktCurUSD"],
        to_monthly(comparisons.loc[in_sample]),
    )
    panel = panel.join(comparisons * scale)

    s2f, s2f_params = build_s2f(panel)

    panel = panel.loc[config.SAMPLE_START : config.SAMPLE_END]
    monthly = to_monthly(panel).join([s2f["fv_s2f"], momentum.rename("momentum")])
    check_missing(panel.drop(columns="TxVolUSD"), "panel_daily")
    check_missing(monthly, "panel_monthly")

    return Panels(panel, monthly, s2f, normal, s2f_params)


def save_check(df: pd.DataFrame, name: str) -> None:
    """Schreibt checks/<name>.csv mit Semikolon und Dezimalkomma, für deutsches Excel."""
    config.CHECKS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.CHECKS_DIR / f"{name}.csv", index_label="date", sep=";", decimal=",")


def main() -> None:
    panel, monthly, s2f, normal, s2f_params = build()

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(config.PANEL_DAILY)
    monthly.to_parquet(config.PANEL_MONTHLY)
    s2f.to_parquet(config.PANEL_S2F)

    # Eingangsdaten des NVT Signals am Stichtag, zum Nachrechnen von Hand (K1)
    window = panel.loc[: config.NVT_CHECK_DATE, ["CapMrktCurUSD", "TxVolUSD"]]
    save_check(window.tail(config.NVT_WINDOW), f"nvt_{config.NVT_CHECK_DATE:%Y-%m-%d}")
    save_check(
        monthly[["CapMrktCurUSD", *config.METHODS, *config.COMPARISONS]], config.PANEL_MONTHLY.stem
    )

    print(f"Panel: {panel.shape[0]} Tage, {panel.shape[1]} Spalten")
    print(
        f"Normalwerte: NVT Signal {normal['nvt']:.4f}, "
        f"Velocity {normal['velocity_1y']:.4f}, c {normal['c']:.6f}"
    )
    print(f"Stock-to-Flow: {len(s2f)} Monate, a {s2f_params['a']:.4f}, b {s2f_params['b']:.4f}")


if __name__ == "__main__":
    main()
