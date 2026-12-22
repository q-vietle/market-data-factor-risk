# Daily feed quality and historical losses

**Keep feed exceptions separate from investment losses.** Between January 2010 and December 18, 2026, the original TSP S Fund series has 59 breaches in 3,982 forecasts (1.48%). The feed shows 34 differences from the exchange calendar and nine large moves. The schedule is a proxy. Review all 43 flags before classifying them.

![Historical losses](../outputs/breaches.png)

## Controlled damage to a copy of the real series

After 300 prices, repeat three faults every 70 observations. Freeze three prices, omit a date and multiply one price by 100 to represent cents in a dollar feed. The intentionally severe frequency tests failure behavior. It does not estimate a real defect rate. Evaluate a 99% historical loss threshold using only the prior 250 observed returns. Align forecasts by date before subtracting them. A missing date creates a longer return interval and excludes that date from the paired comparison.

| Fault | Paired dates | Mean clean VaR | Mean damaged VaR | Forecasts changed | Largest absolute change, bp |
|---|---:|---:|---:|---:|---:|
| Frozen prices | 3,982 | 3.631% | 3.759% | 1,752 | 126.8 |
| Missing dates | 3,926 | 3.630% | 3.648% | 232 | 373.6 |
| Cents in dollar field | 3,982 | 3.631% | 93.553% | 3,891 | 9,732.3 |
| All three | 3,926 | 3.630% | 93.548% | 3,836 | 9,732.5 |

The quote after a unit error appears to fall about 99%. Repeated reversals occupy the extreme order statistics of a 250-observation window. In the combined scenario the recorded breach count falls from 58 to 45 on shared dates even as forecast quality collapses. A lower exception count alone can mislead.

## Alert evaluation

Define a positive date in advance as the third unchanged return, an absent scheduled record, the mis-scaled quote or its reversal. The combined historical copy triggers all 224 expected dates across 168 incidents. Eleven of 4,009 other dates flag (0.274%). These are false positives relative to the injection labels only. They include unlabelled market moves and possible side effects of the injections. The original fund calendar supplies the reference dates for this experiment.

The detector was tested on known single faults in the [unit tests](../tests/test_risk.py). Keep verified shocks, reconcile missing sessions and hold suspect units until corrected.

[Date-level history](../outputs/historical_copy_injections.csv) · [Detection scores](../outputs/alert_performance.csv) · [Impact](../outputs/var_impact.csv) · [Triage](alerts.md)
