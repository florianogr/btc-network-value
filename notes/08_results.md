# Do on-chain metrics explain or predict the Bitcoin price, or do they mostly follow it?

**Answer.** They mostly follow it. NVT, Velocity and MVRV follow market capitalisation (MC); for Metcalfe the test shows no direction. No method predicts MC one month ahead. What looks like explanation is also achieved by a placebo without any network data. We use MC instead of the price because MC is price times supply, and supply changes only slowly and on a fixed schedule.

| | R² levels | R² changes | Cointegration tests passed | Explains | Tracks | Predicts |
|---|---|---|---|---|---|---|
| NVT | 0.96 | 0.12 | 0/3 | no | yes | no |
| Velocity | 0.96 | 0.18 | 2/3 | yes | yes | no |
| Metcalfe | 0.76 | 0.09 | 0/3 | no | no | no |
| MVRV | 0.95 | 0.48 | 2/3 | yes | yes | no |
| Stock-to-flow | 0.83 | -2.24 | – | – | – | – |
| Placebo | 0.97 | 0.11 | 2/3 | yes | yes | no |

**Explains.** A method explains MC in our sense if at least two of three cointegration tests find a positive long-run relationship. Velocity and MVRV do; NVT and Metcalfe pass no test. A high R² in levels is not enough: NVT reaches 0.96 without passing. The label describes a statistical relationship, not a cause. It is also weak evidence: with AIC, artificial MC series unrelated to the metric earn it in 10 to 15% of cases for Velocity and 16 to 20% for MVRV. Compared with these series, at most one of the three tests stays significant for each method (`05_fit_cointegration.md`).

**Tracks.** A method tracks MC if past MC helps to predict the metric but not the other way round. This holds for NVT, Velocity and MVRV. For Metcalfe the test finds no direction.

**Predicts.** A method predicts if it improves one-month forecasts against both the historical mean and momentum. None does. NVT and Velocity show small gains against momentum (R² of 1.8% and 1.7%) that are not significant.

**Comparison with the placebo.** The placebo is the 365-day mean of MC itself. It has the highest R² in levels and the same three labels as Velocity and MVRV. These labels therefore cannot separate a network metric from a smoothed price. Part of the reason is that the price enters the metrics: with volume in BTC instead of USD, the good fit of NVT and Velocity disappears. Only MVRV clearly differs from the placebo, with an R² in changes of 0.48 against 0.11, but realized cap is itself built from past prices.

**What depends on the lag choice.** The table uses AIC. With BIC, three labels of the methods change: NVT would explain MC (2/3), MVRV would not (1/3), and Metcalfe would track MC. For the placebo, the direction changes to "both", so it would no longer count as tracking. Only the results for Velocity hold with both criteria. The forecasts do not depend on this choice.

**What remains open.**
- Failing a test does not prove that there is no relationship. The sample has 177 months, and the forecasts cover only 81.
- Some methods meet the forecast criterion at 3 to 12 months, but so does a simple clock. In our check with unrelated series and slowing growth, about 40% pass as well.
- For stock-to-flow we report only the fit here. Its estimated relationship broke down after February 2019 (`04_s2f_breakdown.md`).
- The results say nothing about qualitative points, such as how easily a metric can be manipulated.
