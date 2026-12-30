# Fit and long-run relationship of the fair values

**What the criteria measure.** Criterion 1 asks how close the fair value (FV) is to market capitalisation (MC). R² compares ln(MC/FV) with the deviations of ln MC from its mean, without a new regression, so it can be negative. Criterion 2 asks whether MC and FV share a stable long-run relationship. We use Johansen, Engle-Granger and an ADF test of ln(MC/FV). A test counts only at the 5% level and only for a positive relationship. The criterion is met if at least two of the three tests pass. All results use 177 months.

| | R² levels | R² changes | Tests passed (AIC) | Tests passed (BIC) |
|---|---|---|---|---|
| NVT | 0.96 | 0.12 | 0 | 2 |
| Velocity | 0.96 | 0.18 | 2 | 2 |
| Metcalfe | 0.76 | 0.09 | 0 | 0 |
| MVRV | 0.95 | 0.48 | 2 | 1 |
| Stock-to-flow | 0.83 | -2.24 | – | – |
| Placebo | 0.97 | 0.11 | 2 | 2 |
| NVT, BTC volume | -0.26 | -0.32 | 0 | 1 |
| Velocity, BTC volume | -0.26 | -0.06 | 0 | 0 |

**Results by method.** Lags are chosen by AIC; BIC is a comparison.
- **NVT** fits well in levels but does not meet criterion 2. It would do so only with BIC.
- **Velocity** meets criterion 2 with both lag choices.
- **Metcalfe** has the weakest fit in levels and passes no test. Johansen finds one relationship, but with a negative coefficient (β = -1.20).
- **MVRV** has by far the best fit in monthly changes and meets criterion 2, but not with BIC.
- **Stock-to-flow** follows the level of MC, but its monthly changes fit far worse than a constant. Its relationship with MC is examined in `04_s2f_breakdown.md`.

**Placebo.** The placebo is the 365-day mean of MC itself and contains no information about the network. Still, it has the highest R² in levels and passes as many tests as Velocity. Meeting both criteria is therefore not enough to show that a method captures fundamental value. MVRV is open to a similar objection, because realized cap values each coin at the price of its last move.

**BTC volume.** Volume in USD is volume in BTC times the price, so the price enters the NVT and Velocity fair values directly. The number of BTC moved per day fell from about 245,000 (2012 average) to about 92,000 (average of January to September 2026), while MC rose strongly. With volume in BTC, R² falls from 0.96 to -0.26, the estimated relationship turns negative and criterion 2 is not met. The good results of NVT and Velocity thus appear to come from the price, not from network use.

**False alarms.** Standard critical values assume even volatility, but Bitcoin was far more volatile in its early years. We therefore replaced ln MC by 1,000 artificial series without any link to the fair values (`cointegration_false_alarms.tex`). With AIC, they still meet criterion 2 in 10 to 15% of cases for Velocity and 16 to 20% for MVRV, depending on the growth assumption; with BIC in at most 4%. Compared with these series, only Engle-Granger stays significant for Velocity (simulated p = 0.003 and 0.019), while ADF does not (0.112 and 0.194). For MVRV, Engle-Granger gives 0.009 and 0.056, ADF 0.057 and 0.072. "Explains" is therefore weak evidence for both methods, somewhat stronger for Velocity, which also passes with BIC.

**Robustness of Metcalfe.** The result does not depend on smoothing: with daily addresses, R² is 0.75 instead of 0.76 and no test passes. The estimated exponent is 2.53 (standard error 0.16) instead of 2, but R² rises only to 0.79. The Engle-Granger test estimates the slope itself, so its p-value of 0.915 is the same for any exponent; without a long-run relationship, the exponent should not be read as a stable parameter.

**Limits.**
- A failed test is not evidence against a relationship. With 177 months, the tests easily miss a slow adjustment.
- Cointegration tests assume a unit root in levels but not in changes. This is not clear here: for ln MC and the MVRV fair value, ADF rejects a unit root in levels while KPSS rejects trend stationarity. For the MVRV fair value, ADF does not reject a unit root in changes either (p = 0.114).
- Johansen passes for no series. For MVRV and the placebo it rejects both r = 0 and r ≤ 1, which does not count under our rule.
- Results for NVT and MVRV depend on the lag choice.
- Zivot-Andrews places a break in ln MC in March 2017, but the cointegration tests assume a constant relationship.
