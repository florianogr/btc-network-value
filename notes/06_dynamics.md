# Who follows whom: market capitalisation or the metric?

**Question.** A fair value (FV) is useful as an anchor only if market capitalisation (MC) moves towards it. If the FV follows MC instead, a gap between the two says little about future prices. We test both directions for four methods and three comparison series, using 177 monthly values.

**Granger tests (Toda-Yamamoto).** The test asks whether past values of one series help to predict the other. The p-values come from a wild bootstrap, which allows for volatility that changes over time. Lags are chosen by AIC; BIC is a comparison.

| | p: MC to metric | p: metric to MC | Result (AIC) | Result (BIC) |
|---|---|---|---|---|
| NVT | <0.001 | 0.077 | metric follows MC | metric follows MC |
| Velocity | <0.001 | 0.061 | metric follows MC | metric follows MC |
| Metcalfe | 0.057 | 0.232 | none | metric follows MC |
| MVRV | <0.001 | 0.221 | metric follows MC | metric follows MC |
| Placebo | <0.001 | 0.090 | metric follows MC | both |
| NVT, BTC volume | 0.011 | 0.680 | metric follows MC | none |
| Velocity, BTC volume | 0.029 | 0.058 | metric follows MC | none |

- **NVT, Velocity and MVRV** follow MC with both lag choices. None of them helps to predict MC at the 5% level.
- **Metcalfe** shows no direction with AIC and follows MC with BIC.

**Comparison with the placebo.** The placebo is the 365-day mean of MC, so it follows MC by construction. With AIC it gives the same result as NVT, Velocity and MVRV. The pattern is therefore not specific to network metrics. Part of it is built in: volume in USD contains the price, and realized cap values coins at past prices. With BTC volume the result depends on the lag choice.

**What the VECM adds.** The VECM asks which side closes the gap between MC and FV. It covers the series that meet criterion 2: Velocity, MVRV and the placebo. With the estimated β, the metric adjusts in all three cases (p = 0.022 for Velocity, below 0.001 for the others), and MC never corrects. For the placebo, MC even moves further away from the FV (α = 0.773, p = 0.007). With β = 1, the gap is ln(MC/FV) itself, and the picture changes. For Velocity, MC corrects by about 9% of the gap per month (p = 0.017) and the metric does not. For MVRV, neither side adjusts significantly. Only the placebo still adjusts to MC (p = 0.006).

**What the bounds test adds.** It confirms a long-run relationship only for NVT (F = 7.25, β = 1.16). Velocity, MVRV, Metcalfe and the placebo stay below the lower bound of 4.94, and Velocity with BTC volume is inconclusive. Criterion 2 with AIC gave the opposite picture, so the evidence for a long-run relationship depends on the test.

**Limits.**
- "Not significant" does not prove that a metric has no influence on MC. For Velocity (p = 0.061) and NVT (p = 0.077) the result is close to the 5% level.
- The bounds test explains MC by the metric and assumes that the metric does not react to the level of MC. The other two tests suggest that it does, so its results should be read with caution.
- The Toda-Yamamoto test uses one extra lag, which assumes that monthly changes are stationary. For the MVRV fair value this is not certain (see `05_fit_cointegration.md`).
- The VECM p-values treat β as known, although it is estimated.
- Predicting is not causing, and all tests use the full sample. They do not show whether a metric would have improved real-time forecasts.
