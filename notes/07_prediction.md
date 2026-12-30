# Do the metrics predict market capitalisation?

**Approach.** We forecast the change in ln MC (market capitalisation) over the next 1, 3, 6 and 12 months; one month is the main result. The predictor is ln(MC/FV), the gap between MC and the fair value (FV). Each forecast uses only data known at that time. The first is made at the end of December 2019 and the last target month is September 2026, which gives 81 one-month forecasts. We compare forecasts with and without the metric for three benchmarks: the historical mean, momentum (the change in ln MC over the past 12 months) and a clock (the logarithm of days since the first block). R² is the reduction in squared errors from adding the metric; a negative value means that the metric makes forecasts worse. The p-values come from the Clark-West test. A metric meets the criterion if R² > 0 and p < 0.05 against both the historical mean and momentum.

**Results for one month.** Each cell shows R² in % and the p-value.

| | Historical mean | Momentum | Clock | Met |
|---|---|---|---|---|
| NVT | 3.2 (0.033) | 1.8 (0.077) | -0.6 (0.905) | no |
| Velocity | 1.1 (0.109) | 1.7 (0.084) | -0.4 (0.455) | no |
| Metcalfe | 5.2 (0.004) | -0.3 (0.016) | -3.9 (0.577) | no |
| MVRV | -5.4 (0.652) | -13.4 (0.862) | -3.9 (0.500) | no |
| Clock | 3.1 (0.027) | 1.4 (0.072) | – | no |
| ln MC alone | 3.3 (0.020) | 1.6 (0.046) | 3.5 (0.057) | yes |

- **NVT and Metcalfe** beat the historical mean but not momentum.
- **Velocity** gives small gains that are not significant.
- **MVRV** makes forecasts worse against all three benchmarks.

None of the four methods meets the criterion. The level of MC alone does, and so do NVT and Velocity with BTC volume. This is not evidence for network use: BTC volume does not contain the price, so ln(MC/FV) of these two series mostly reflects the level of MC.

**Comparison with the clock.** The clock contains no information about the network, yet it does about as well as NVT. Once it is included, none of the four methods improves the one-month forecast. The gains over the historical mean thus seem to reflect that Bitcoin's growth has slowed over time. The figure `forecast_errors.pdf` shows that they are also uneven: NVT and Metcalfe lose in the 2020–21 rise and gain mainly in 2022.

**Longer horizons.** Metcalfe meets the criterion at 3, 6 and 12 months, Velocity at 6 and 12, and NVT at 12. MVRV never does. However, the clock meets it at all three horizons as well. Against the clock, NVT, Velocity and Metcalfe have a negative R² at every horizon, and the small gain of MVRV at 12 months (2.9%) is not significant (p = 0.123).

**Limits.**
- The period from 2020 covers few market cycles. With 81 forecasts, small true gains are easily missed.
- Longer horizons overlap, so the 12-month forecasts cover fewer than seven independent periods. We also ran a check with 1,000 artificial MC series that are unrelated to the metric. With constant growth, the NVT fair value still meets the criterion in 9% of them at one month and in 14% at 12 months (Metcalfe: 4% and 7%).
- If the growth of the artificial series slows over time, as it did for Bitcoin, these shares rise to between 39% and 45% at every horizon. The gap ln(MC/FV) then works like a clock. Passing the criterion is therefore weak evidence for a metric, especially at longer horizons.
- We test nine series at one month, so a single pass close to p = 0.05 may be chance.
- The forecasts do not consider trading costs or risk, so they do not show whether a strategy would be profitable.
