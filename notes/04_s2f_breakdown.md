# Why stock-to-flow stops fitting after February 2019

**Placebo test.** We repeat PlanB's regression on the same 104 months but replace stock-to-flow (SF) with variables that contain no information about scarcity. The logarithm of days since the first block fits slightly better than SF up to February 2019 (R² 0.94 against 0.92). With parameters fixed after that date, its error is also about half as large: the RMSE of ln(MC/FV) is 0.73 against 1.44 for SF. A simple month count reaches an R² of 0.87 but fails completely afterwards (RMSE 4.92). A high R² before 2019 is therefore easy to obtain with a trending variable and says little about later fit. The Durbin-Watson statistics (0.09 to 0.33, where 2 means no autocorrelation) show that deviations persist for many months, which is a typical warning sign of a spurious regression. Measuring the flow over 365 days instead of one month does not help SF (RMSE 1.91 after February 2019).

**Structural break test.** We let the constant and the exponent change from March 2019. The exponent falls from 3.33 (standard error 0.19) to 1.58 (0.10). The hypothesis of no change is rejected (F = 53.9). The standard p-value is below 0.001. The simulated p-value, which accounts for the persistence of the deviations, is 0.001. Market capitalisation still rises with SF, but much less than PlanB's estimate implies.

**What follows for "Stock-to-flow explains the Bitcoin price".** Our results do not support this claim. The fit up to 2019 cannot be told apart from that of a time trend, and the estimated relationship did not hold afterwards. This does not show that scarcity is irrelevant for the price. It shows that this regression is not evidence for it.

**Limits.**
- The time trend is a benchmark, not an explanation. It also overshoots: in September 2026 it implies USD 5,537bn, while MC is USD 1,679bn.
- SF moves mainly at halvings, and only two fall into the period after February 2019. The exponent of 1.58 therefore rests on very few events.
- The simulated p-value assumes AR(1) errors. The estimated monthly persistence is 0.88. If it is set to 0.95 or 0.98 instead, the p-value rises to 0.012 and 0.044 (10,000 simulations each). The hypothesis of no change is still rejected at the 5% level, but only narrowly in the second case.
- The break date is the end of PlanB's sample. The test shows that the relationship differs before and after this date, not when exactly or why it changed.
