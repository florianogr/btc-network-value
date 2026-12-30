# Datenquellen

Jede Datei in `data/raw/` steht hier mit Quelle, Abrufzeitpunkt und dem Skript, das sie erzeugt hat.
Rohdaten werden nach dem Download nie bearbeitet.

| | |
|---|---|
| Datenstand | `data/raw/2026-11-03/` |
| Abgerufen | 03.11.2026, 22:23 Uhr MEZ (UTC+1), von Florian |
| Skript | `scripts/01_download.py` (Funktionen in `src/nvm/data.py`) |
| Software | Python 3.12, Versionen aller Pakete in `uv.lock` |

## Übersicht

| Datei | Quelle | Abgerufen | Zeitraum | Zeilen |
|---|---|---|---|---|
| `coinmetrics_btc_daily.csv` | Coin Metrics Community API | 03.11.2026, 22:23:38 MEZ | 03.01.2009 – 02.11.2026 | 6.513 |
| `blockchain_com_estimated-transaction-volume-usd.csv` | blockchain.com Charts API | 03.11.2026, 22:23:38 MEZ | 28.08.2010 – 28.10.2026 | 5.884 |

Die Uhrzeiten sind die Zeitstempel der gespeicherten Dateien.

## [1] Coin Metrics – Community Network Data

- **Anbieter:** Coin Metrics Inc.
- **Website:** <https://coinmetrics.io/community-network-data/>
- **Dokumentation:** <https://docs.coinmetrics.io/api/v4/>
- **Endpunkt:** `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics`, abgerufen über
  das Python-Paket `coinmetrics-api-client` mit Asset `btc`, Frequenz `1d` und Start 03.01.2009
  (`config.DOWNLOAD_START`). Ohne API-Key, also die freie Community-Version.
- **Lizenz:** Creative Commons BY-NC 4.0. Coin Metrics muss als Quelle genannt werden.
- **Datei:** `coinmetrics_btc_daily.csv`

| Metrik | Inhalt | Verwendet für | Daten ab |
|---|---|---|---|
| `PriceUSD` | Preis in USD | alle Modelle | 18.07.2010 |
| `CapMrktCurUSD` | Marktkapitalisierung in USD | NVT, Metcalfe, S2F, MVRV | 18.07.2010 |
| `CapMVRVCur` | MVRV-Verhältnis | Realized Cap = `CapMrktCurUSD / CapMVRVCur` | 18.07.2010 |
| `AdrActCnt` | aktive Adressen pro Tag | Metcalfe | 03.01.2009 |
| `SplyCur` | umlaufende Menge in BTC | Stock-to-Flow (Bestand) | 03.01.2009 |
| `IssTotNtv` | neu geschürfte BTC pro Tag | Stock-to-Flow (Zufluss) | 09.01.2009 |
| `TxCnt` | Anzahl Transaktionen pro Tag | derzeit nicht verwendet | 03.01.2009 |
| `HashRate` | Hashrate | derzeit nicht verwendet | 09.01.2009 |

Alle Metriken enden am 02.11.2026. Die mitgelieferten Spalten `SplyCur-status` und
`SplyCur-status-time` sind leer. `02_build_panel.py` übernimmt sie nicht ins Panel.

**Zitiervorschlag:** Coin Metrics (2026): Community Network Data, Bitcoin, Tagesdaten.
<https://coinmetrics.io/community-network-data/>, abgerufen am 03.11.2026.

## [2] blockchain.com – Charts API

- **Anbieter:** Blockchain.com
- **Website:** <https://www.blockchain.com/explorer/charts/estimated-transaction-volume-usd>
- **Endpunkt:**
  `https://api.blockchain.info/charts/estimated-transaction-volume-usd?timespan=all&format=json&sampled=false`
- **Inhalt:** geschätztes On-chain-Transaktionsvolumen in USD pro Tag. Verwendet für NVT und Velocity.
- **Nutzung:** frei abrufbar, es gelten die Nutzungsbedingungen von Blockchain.com.
- **Datei:** `blockchain_com_estimated-transaction-volume-usd.csv`

**Zitiervorschlag:** Blockchain.com (2026): Estimated Transaction Value (USD).
<https://www.blockchain.com/explorer/charts/estimated-transaction-volume-usd>, abgerufen am 03.11.2026.

## Vergleichswerte aus PlanB (2019)

Für `output/tables/s2f_replication.tex` (Konstanten in `config.PLANB_2019`): Zeitraum 12/2009 bis 02/2019,
111 Monate, Konstante 14,6, Exponent 3,3, R² 0,95. Die Werte sind aus der Veröffentlichung übernommen,
nicht von uns berechnet.

**Quelle:** PlanB (2019): Modeling Bitcoin's Value with Scarcity. Medium, März 2019.

## Ereignisdaten (in `src/nvm/config.py`)

- **Bitcoin-Halvings** bei den Blockhöhen 210.000, 420.000, 630.000 und 840.000: 28.11.2012,
  09.07.2016, 11.05.2020 und 20.04.2024. Nachprüfbar über einen Block-Explorer, z. B.
  <https://www.blockchain.com/explorer>.

## Stichprobe und Vorlauf

- **Analysezeitraum:** 01.01.2012 – 30.09.2026 (`config.SAMPLE_START`, `config.SAMPLE_END`), also
  5.387 Tage bzw. 177 Monate. September 2026 ist der letzte Monat mit vollständigen Daten
  aus beiden Quellen. Die Out-of-sample-Phase beginnt am 01.01.2020.
- **Vorlauf aus 2011:** Die Rohdaten reichen weiter zurück (Coin Metrics bis 2009, blockchain.com bis
  August 2010). Daten vor 2012 fließen außer bei Stock-to-Flow nicht in die
  Analyse ein. Sie werden nur als Vorlauf für gleitende Kennzahlen genutzt, damit diese am 01.01.2012 schon einen Wert haben:
  - Metcalfe: die letzten 29 Tage von 2011
  - NVT Signal: die letzten 89 Tage von 2011
  - Velocity, Stock-to-Flow (`sf`) und Placebo: das ganze Jahr 2011
  - Momentum: die zwölf Monatswerte von 2011
- **Stock-to-Flow (F11):** Die Schätzung braucht Werte ab Juli 2010, dem ersten Monat mit Preisdaten.
  Sie stehen in einem eigenen Panel `panel_s2f` mit 195 Monatswerten von 07/2010 bis 09/2026.
- **Panel:** `scripts/02_build_panel.py` berechnet die Kennzahlen auf der ganzen Historie und
  schneidet erst danach auf den Analysezeitraum zu. Im Analysezeitraum fehlt bei keiner Kennzahl
  ein Wert. Das Skript bricht ab, falls doch.

## Kennzahlen

| Spalte | Formel | Umsetzung |
|---|---|---|
| `CapRealUSD` | `CapMrktCurUSD / CapMVRVCur` | `metrics.realized_cap` |
| `nvt` | `CapMrktCurUSD` / Mittel von `TxVolUSD` über 90 Tage, mind. 81 Tage (90 %) vorhanden | `metrics.nvt` (NVT Signal nach Kalichkin 2018) |
| `velocity_1y` | (Mittel von `TxVolUSD` über 365 Tage × 365) / `CapMrktCurUSD`, mind. 330 Tage (90 %) vorhanden | `metrics.velocity` (Quantitätstheorie MV = PQ), entspricht 365 / NVT mit 365-Tage-Fenster |
| `sf` | `SplyCur / (SplyCur − SplyCur vor 365 Tagen)` | `metrics.stock_to_flow`, für den Robustheitstest |
| `sf_planb` | (`SplyCur` am Monatsende − 1.000.000) / (Summe von `IssTotNtv` im Monat × 12), nur in `panel_s2f` (F19) | `metrics.stock_to_flow_planb` |
| `metcalfe` | (Mittel von `AdrActCnt` über 30 Tage)², alle 30 Tage vorhanden (K4, F18) | `metrics.metcalfe_value` |
| `momentum` | ln `CapMrktCurUSD` minus ln `CapMrktCurUSD` vor 12 Monaten, nur im Monatspanel (F28) | `metrics.momentum` |
| `metcalfe_daily` | `AdrActCnt²` ohne Glättung, nur für den Robustheitstest (F18) | `metrics.metcalfe_value` mit `window=1` |

Fenstergrößen und Mindestzahl der Tage stehen in `src/nvm/config.py`. Nummern in Klammern
(K1, F3, ...) verweisen auf das Annahmen-Dokument. Die aktiven Adressen werden über 30 Tage gemittelt,
weil am Wochenende weniger Adressen aktiv sind.

## Fair Values

Alle Fair Values (FV) sind Marktkapitalisierungen in USD und stehen im Tages- und im Monatspanel.
Ausnahme: `fv_s2f` gibt es nur monatlich, in `panel_s2f` und im Monatspanel.

| Spalte | Formel | Annahme |
|---|---|---|
| `fv_nvt` | Mittel von `TxVolUSD` über 90 Tage × normales NVT Signal | K1 |
| `fv_velocity` | (Mittel von `TxVolUSD` über 365 Tage × 365) / normale Velocity | K3 |
| `fv_metcalfe` | c × `metcalfe` | K4 |
| `fv_mvrv` | `CapRealUSD` | K5 |
| `fv_s2f` | exp(a) × `sf_planb`^b | F19 |

- **Umsetzung:** `metrics.fair_values`, die Normalwerte kommen aus `metrics.normal_values`.
- **Normalwerte (F3):** Das normale NVT Signal, die normale Velocity und c = `CapMrktCurUSD / metcalfe`
  sind geometrische Mittel über die 177 Monatswerte (letzter Tag des Monats). Beide Panels nutzen
  dieselben Konstanten. `02_build_panel.py` gibt sie beim Lauf aus.
- **Folge:** Im Monatspanel ist der Mittelwert von ln(MC / FV) für NVT, Velocity und Metcalfe null.
  Für MVRV gilt das nicht, weil dort keine Konstante geschätzt wird.
- **Ganze Stichprobe:** Die Normalwerte nutzen Daten bis September 2026. Ein Fair Value für 2020
  enthält also Informationen, die 2020 noch nicht bekannt waren.
- **Stock-to-Flow (F19):** a und b kommen aus der Regression ln(`CapMrktCurUSD`) = a + b · ln(`sf_planb`),
  geschätzt mit OLS über 104 Monate von 07/2010 bis 02/2019 (`econometrics.fit_s2f`). Die Standardfehler
  sind nach Newey-West mit 12 Lags berechnet, ohne Korrektur für kleine Stichproben. Nach 02/2019 bleiben
  a und b fest.
- **Kontrolle:** `checks/nvt_2020-12-31.csv` enthält Marktkapitalisierung und Transaktionsvolumen der
  90 Tage bis einschließlich 31.12.2020, um das NVT Signal von Hand nachzurechnen. Die Datei
  erzeugt `02_build_panel.py`.
- **Nachrechnen in Excel:** `checks/panel_monthly.csv` enthält die 177 Monatswerte von MC, Fair Values und
  Vergleichsreihen. Beide Dateien in `checks/` haben Semikolon als Trennzeichen und Komma als Dezimalzeichen.

## Vergleichsreihen

Drei Reihen im Tages- und im Monatspanel, die nur zum Vergleich in den Tests dienen (`config.COMPARISONS`).
Sie sind keine Methoden und erscheinen nicht in den Abbildungen.

| Spalte | Formel vor der Skalierung | Annahme |
|---|---|---|
| `fv_placebo` | Mittel von `CapMrktCurUSD` über 365 Tage, mind. 330 Tage vorhanden | F24 |
| `fv_nvt_btc` | Mittel von `TxVolUSD / PriceUSD` über 90 Tage, mind. 81 Tage vorhanden | F8 |
| `fv_velocity_btc` | Mittel von `TxVolUSD / PriceUSD` über 365 Tage × 365, mind. 330 Tage vorhanden | F8 |

- **Skalierung (F3):** Jede Reihe wird mit dem geometrischen Mittel von MC / Reihe über die 177 Monatswerte
  multipliziert. Der Mittelwert von ln(MC / FV) ist dadurch null.
- **Volumen in BTC (F8):** Die Reihen werden nicht wieder mit dem Preis multipliziert. Sie zeigen, was vom
  Zusammenhang bleibt, wenn der Preis nicht im Fair Value steckt.

## Fit und Kointegration

Umsetzung in `scripts/03_long_run.py`, 177 Monatswerte. Lags nach AIC, höchstens 12 Monate (F22).

- **Fit (T1), `fit.tex`:** R² = 1 − Summe(ln(MC / FV)²) / Summe((ln MC − Mittelwert)²) ohne neue Regression,
  kann negativ sein. RMSE ist die Wurzel aus dem Mittel von ln(MC / FV)². Beides auch für Monatsveränderungen.
- **Einheitswurzeln (F4), `unit_roots.tex`:** ADF, KPSS und Zivot-Andrews mit Konstante und Trend, dazu ADF
  der Monatsveränderungen mit Konstante. KPSS kennt keine Auswahl nach AIC und nutzt die automatische
  Bandbreite von statsmodels. Zivot-Andrews wählt die Lags einmal ohne Bruch und sucht den Bruch in den
  mittleren 70 % der Stichprobe.
- **Kointegration (T2, F5), `cointegration.tex`:** Johansen mit freier Konstante, Engle-Granger (ln MC auf ln FV)
  und ADF auf ln(MC / FV). Beta stammt aus Johansen: ln MC = Konstante + Beta × ln FV. Johansen nutzt
  mindestens einen Lag.
- **Regel (F5, F23):** Kriterium 2 ist erfüllt, wenn mindestens zwei der drei Tests auf dem 5-%-Niveau
  bestanden sind (F5). Ein Test zählt nur bei positivem Zusammenhang, Johansen nur bei genau einer
  Beziehung (F23).

### Kontrollrechnung (F31), `cointegration_false_alarms.tex`

Wie oft besteht ein Fair Value Kriterium 2, obwohl er keinen Bezug zur MC hat? Die üblichen Grenzwerte setzen eine
gleichmäßige Schwankung voraus, Bitcoin schwankte früher aber viel stärker als heute.

- **Künstliche MC:** dieselben 1.000 Reihen je Wachstumsvariante wie bei den Prognosen (F29, Abschnitt „Prognosen“),
  erzeugt in `simulation.artificial_ln_mc`. Hier zählen nur die 177 Monate ab 01/2012.
- **Reihen:** unverändertes ln FV von NVT, Velocity, Metcalfe, MVRV und Placebo.
- **Anteil bestanden:** `econometrics.cointegration_tests` mit AIC und mit BIC, Regel nach F5 und F23.
- **Simulierte p-Werte:** p = (1 + Zahl der künstlichen Reihen mit mindestens so extremem Testwert) / 1.001. Extrem heißt
  beim Trace-Test (r = 0) mindestens so groß, beim t-Wert von Engle-Granger und ADF höchstens so groß. Die p-Werte
  vergleichen nur den Testwert. Vorzeichen und Zahl der Beziehungen (F23) prüfen sie nicht.
  In der Tabelle steht EG für Engle-Granger.
- **Rechenzeit:** rund 20 Sekunden, verteilt auf mehrere Prozesse (`config.WORKERS`). Deren Zahl ändert die Ergebnisse nicht.

### Robustheit von Metcalfe (K4, F18, F32), `metcalfe_robustness.tex`

- **Varianten:** 30-Tage-Mittel der Adressen mit Exponent 2 (Hauptvariante), Tageswert mit Exponent 2 (`metcalfe_daily`,
  skaliert wie in F3) und 30-Tage-Mittel mit geschätztem Exponenten.
- **Schätzung (F32):** OLS von ln MC auf Konstante und ln n, 177 Monate, Newey-West mit 12 Lags
  (`econometrics.fit_metcalfe`).
- **Engle-Granger:** p-Wert mit Lags nach AIC. Der Test schätzt die Steigung selbst, deshalb hängt er nicht vom Exponenten ab.
- **Bestandene Tests:** beim geschätzten Exponenten „--“, weil der ADF-Test auf ln(MC / FV) nur für einen festen
  Exponenten gilt.

## Wer folgt wem

Umsetzung in `scripts/07_dynamics.py`, 177 Monatswerte, vier Methoden ohne Stock-to-Flow und die drei
Vergleichsreihen (`config.TEST_SERIES`). Lags höchstens 12 Monate (F22).

- **Granger nach Toda-Yamamoto (T3, F25), `dynamics.tex`:** VAR in ln MC und ln FV in Niveaus mit Konstante,
  p nach AIC (zum Vergleich BIC), mindestens 1. Geschätzt mit p + 1 Lags, der F-Test prüft nur die ersten p
  Lags der anderen Reihe.
- **Wild Bootstrap (F25, F26):** Die Residuen der Regression ohne die getesteten Regressoren bekommen in jedem
  Monat ein zufälliges Vorzeichen, die Regressoren bleiben fest. 10.000 Ziehungen, `config.BOOTSTRAP_SEED`
  als fester Seed. p = (1 + Zahl der F-Werte, die mindestens so groß sind wie unserer) / 10.001.
- **VECM (F26), `vecm.tex`:** nur für Reihen, die Kriterium 2 mit AIC erfüllen, mit den Lags aus Johansen und
  freier Konstante. Beta aus dem VECM und zum Vergleich 1. Alpha aus OLS der Veränderung auf Konstante,
  ln MC − Beta × ln FV im Vormonat und die Lags beider Veränderungen. Alpha der MC negativ: Der Markt
  korrigiert. Alpha der Kennzahl positiv: Die Kennzahl korrigiert.
- **Bounds-Test (F4, F27), `bounds.tex`:** ARDL von ln MC auf ln FV mit freier Konstante (Fall 3), Lags beider
  Reihen nach AIC, mindestens je 1. Grenzen 4,94 und 5,73 (5 %, ein Regressor) aus Pesaran, Shin und Smith (2001).
  `bounds_test` in statsmodels nimmt bei einem Regressor die Grenzen für zwei, deshalb wird nur der F-Wert
  übernommen.

## Prognosen

Umsetzung in `scripts/04_prediction.py`, Einstellungen in `config.py`. Vier Methoden ohne Stock-to-Flow, die drei
Vergleichsreihen, die Uhr und ln MC allein.

- **Ziel (T4, F6):** Veränderung von ln MC über 1, 3, 6 und 12 Monate, Hauptergebnis ist 1 Monat.
- **Schätzung (F6):** OLS mit Konstante, wachsendes Fenster ab 01/2012. Am Monatsende t zählen nur Paare, deren
  Zielwert in t schon bekannt ist. Erste Prognose Ende 12/2019, letzter Zielmonat 09/2026: 81, 79, 76 und 70
  Prognosen für 1, 3, 6 und 12 Monate. Regressor ist ln(MC / FV). Der Normalwert verschiebt ihn nur um eine
  Konstante und ändert die Prognosen nicht.
- **Vergleiche (F28, F29):** historischer Mittelwert (nur Konstante), Momentum und Uhr, jeweils ohne und mit Kennzahl.
  Die Uhr ist ln(Tage seit dem 03.01.2009).
- **OOS-R²:** 1 − Summe der quadrierten Fehler mit Kennzahl / ohne Kennzahl.
- **Clark-West-Test:** einseitig, Newey-West mit h − 1 Lags, Normalverteilung.
- **Regel:** bestanden, wenn R² > 0 und p < 0,05 gegen den historischen Mittelwert und gegen Momentum. Der Vergleich
  mit der Uhr zählt nicht mit.
- **Ausgaben:** `prediction.tex` (1 Monat), `prediction_horizons.tex` (3, 6 und 12 Monate, vier Methoden und Uhr),
  `forecast_errors.pdf` (kumulierte Fehler² des historischen Mittelwerts minus Fehler² des Modells, 1 Monat).

### Kontrollrechnung (F29), `prediction_false_alarms.tex`

Wie oft besteht eine Kennzahl T4, obwohl sie keinen Bezug zur MC hat? Je Variante 1.000 künstliche Reihen für
ln MC, `config.FALSE_ALARM_SEED` als fester Seed.

- **Künstliche MC:** Δln MC = Wachstum + Abweichung, ab 01/2012. Die Abweichungen kommen aus den Daten und bekommen in
  jedem Monat ein zufälliges Vorzeichen. Die Werte von 2011 bleiben wie in den Daten, das Momentum braucht sie.
- **Wachstum:** gleichbleibend (Mittelwert von Δln MC) oder nachlassend (Regression von Δln MC auf Konstante und
  Δln(Tage seit dem 03.01.2009)), jeweils über 177 Monate.
- **Kennzahl:** ln(MC / FV) mit der künstlichen MC und dem unveränderten ln FV von NVT und Metcalfe.
- **Rechnung:** `econometrics.batch_prediction_passed`, dieselbe Regel wie oben, für alle Reihen zugleich.

## Ergebnistabelle

Umsetzung in `scripts/08_results.py`, Ausgabe `results.tex` (F13, T6, F30). Zeilen: fünf Methoden und das Placebo.
Die Richtung aus dem Granger-Test steht nur in `dynamics.tex`.

| Spalte | Bedingung für „yes“ |
|---|---|
| Explains | mindestens zwei der drei Kointegrationstests bestanden, Lags nach AIC |
| Tracks | Ergebnis „metric follows MC“ im Granger-Test, Lags nach AIC |
| Predicts | T4 bei 1 Monat bestanden, gegen den historischen Mittelwert und gegen Momentum (F28) |

Für Stock-to-Flow enthält die Tabelle nur den Fit (F10), sonst „--“.

## Tests zu Stock-to-Flow

Umsetzung in `scripts/05_s2f.py` und `econometrics.py`, Einstellungen in `config.py`.

- **Placebo (F20), `s2f_placebo.tex`:** gleiche Regression auf denselben 104 Monaten, aber mit einer anderen
  erklärenden Variable: Monatsnummer (0 = Juli 2010), ln(Tage seit dem ersten Block am 03.01.2009) und
  ln(`sf`) mit 365-Tage-Zufluss. Konstante und Steigung bleiben nach 02/2019 fest. RMSE ist die Wurzel aus
  dem mittleren quadrierten ln(MC / FV), DW die Durbin-Watson-Statistik.
- **Strukturbruch (F21), `s2f_break.tex`:** Regression über 195 Monate mit eigener Konstante und eigenem
  Exponenten ab 03/2019. Der F-Wert testet mit Newey-West-Fehlern (12 Lags), ob beide gleich geblieben sind.
- **Simulierter p-Wert (F21):** 2.000 Reihen ohne Bruch aus der Regression über alle Monate plus AR(1)-Fehler
  mit normalverteilten Schocks, `config.S2F_SEED` als fester Seed.
  p = (1 + Zahl der F-Werte, die mindestens so groß sind wie unserer) / 2.001.
  Zum Vergleich mit je 10.000 Reihen und vorgegebener Persistenz (AR(1)-Koeffizient) von 0,95 und 0,98.

## Hinweise

- **Realized Cap und Transaktionsvolumen:** `CapRealUSD` und `TxTfrValAdjUSD` sind in der Coin
  Metrics Community API nicht frei verfügbar. Realized Cap wird deshalb als
  `CapMrktCurUSD / CapMVRVCur` berechnet (`nvm.metrics.realized_cap`). Das Volumen für NVT kommt
  von blockchain.com und ist eine Schätzung.
- **Lücken bei blockchain.com:** Zwischen 28.08.2010 und 28.10.2026 fehlen rund 20 Tage. Im
  Analysezeitraum sind es 8 einzelne Tage: 11.12.2021, 21.12.2021, 24.12.2021, 14.07.2023,
  14.11.2023, 30.06.2024, 18.11.2024 und 24.06.2025. Die Rohdaten werden nicht aufgefüllt.
  `TxVolUSD` ist an diesen Tagen im Panel leer. Das NVT mittelt über die vorhandenen Tage. Im
  ungünstigsten 90-Tage-Fenster sind 87 Tage vorhanden (Dezember 2021), im ungünstigsten
  365-Tage-Fenster 351.

## Abgerufen, aber nicht verwendet

Diese Daten waren im ersten Datenstand enthalten. Am 10.11.2026 wurden sie entfernt, weil die
Aufgabe keine Kontrollvariablen verlangt. Sie bleiben in der Git-Historie (Commit `414a4dc`).

- **FRED:** SP500, NASDAQCOM, VIXCLS, DGS10, DFF, DTWEXBGS
- **Yahoo Finance:** Gold-Future (`GC=F`) und S&P 500 (`^GSPC`)
- **Farside Investors:** tägliche Zuflüsse in US-Spot-Bitcoin-ETFs

## Getestet, aber nicht erreichbar

- **SoSoValue** (<https://sosovalue.com/>): blockt automatische Abrufe
- **Stooq** (<https://stooq.com/>): der Download verlangt JavaScript
