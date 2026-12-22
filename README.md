# Backtesting 99% Value at Risk on 16 years of fund returns

This is a validation report on one-day 99% Value at Risk (VaR) for the TSP S Fund, a US stock index fund for federal employees. It compares historical simulation over 250 days with a volatility-scaled version on 3,922 daily forecasts, using Kupiec, Christoffersen and Diebold-Mariano tests. Breaches of historical simulation cluster, and its breach rate rises with market turbulence. Volatility scaling removes the clustering and lowers the forecast loss, but it sets VaR too high after turbulent periods.

## Data

Daily share prices from January 2010 to December 18, 2026, published by the [Thrift Savings Plan](https://www.tsp.gov/data/fund-price-history.csv). Forecasts start on March 31, 2011. The price checks find no duplicate or invalid prices, 34 dates that differ from the New York Stock Exchange calendar, and nine daily moves above 7%. All prices are kept.

## Method

- **Historical simulation.** VaR for a day is the third-largest loss of the previous 250 days.
- **Volatility-scaled.** Each past loss is divided by the volatility forecast for its day. The third-largest scaled loss is multiplied by today's forecast. Volatility uses the RiskMetrics decay of 0.94, which was not tuned here.

Both forecasts use earlier days only, and a [test](tests/test_risk.py) checks this.

The third-largest of 250 losses is a common reading of "the worst 1%". If days were independent, the next loss would exceed it with probability 3/251, or 1.2%. The expected number of breaches is therefore 47, slightly above the nominal 39.

## Backtest

| | Historical simulation | Volatility-scaled |
|---|---:|---:|
| Breaches (47 expected) | 59 | 41 |
| Kupiec test against 1.2% | p = 0.09 | p = 0.38 |
| Kupiec test against 1% | p = 0.003 | p = 0.78 |
| Breach rate on the day after a breach | 10.2% | 0% |
| Christoffersen test of independence | p < 0.001 | p = 0.35 |
| Average VaR | 3.63% | 3.51% |
| Quantile loss (basis points) | 5.43 | 4.37 |

For historical simulation, the number of breaches gives a mixed answer that depends on the benchmark rate. The timing is clearer: the breach rate is 10.2% on the day after a breach and 1.4% on other days.

<p align="center"><img src="outputs/simple_threshold.png" width="860" alt="Daily losses from 2011 to 2026 with historical-simulation VaR as a step line and 59 breaches as dots. The line stays at 9.8 percent for a year after March 2020"></p>

The step line shows why. VaR reaches 9.8% on March 19, 2020 and stays there until March 12, 2021, set by the single loss of March 18, 2020. Once the crash leaves the 250-day window, VaR falls to 3.8% within a week. The year 2021 has no breaches, and for its first ten weeks only a loss above 9.8% would have counted.

The next check is how a method with a shorter memory behaves in the same period.

<p align="center"><img src="outputs/two_thresholds.png" width="860" alt="Both VaR forecasts from January 2020 to June 2021. The volatility-scaled forecast peaks at 21.8 percent in March 2020 and falls back within months"></p>

The volatility-scaled forecast rises within days and falls back within months. It also overshoots. On March 25, 2020 it is 21.8%, while the largest loss in the whole file is 14.4%.

## Results by market state

To see whether this holds beyond 2020, each day is assigned to a tercile of the standard deviation of the 20 returns before it. The cut points use the full sample, so this is a diagnostic and could not be run in real time.

<p align="center"><img src="outputs/by_state.png" width="620" alt="Breach rates with 95 percent intervals. Historical simulation: 0.9, 1.4 and 2.2 percent for calm, middle and turbulent. Volatility-scaled: 1.5, 1.2 and 0.5 percent"></p>

The two methods err in opposite directions. The breach rate of historical simulation rises from 0.9% after calm periods to 2.2% after turbulent ones (p = 0.02 for equal rates). The rate of the volatility-scaled version falls from 1.5% to 0.5% (p = 0.02). Volatility tends to return to its average: over the next 20 days it is 29% higher after calm periods and 13% lower after turbulent ones. The scaled forecast assumes it stays where it is.

## Sensitivity

**Order statistic.** The verdict on the breach count depends on which loss represents the worst 1%.

| Historical simulation | Breaches | Expected | Kupiec against 1% | Christoffersen |
|---|---:|---:|---:|---:|
| Third-largest loss | 59 | 47 | p = 0.003 | p < 0.001 |
| Second-largest loss | 39 | 31 | p = 0.97 | p < 0.001 |
| Interpolated quantile | 65 | 47 to 63 | p < 0.001 | p < 0.001 |

With the second-largest loss the count matches the nominal 1%. Breaches cluster under all three rules.

**The 2020 crash.** The scaled version has a 19% lower quantile loss (p = 0.04). The weeks from February 20 to March 31, 2020 supply 51% of this gain. Without them the reduction is 11% (p = 0.004).

**Window and decay.** With a 500-day window, historical simulation still clusters (p = 0.001). With a decay of 0.97 the scaled version reacts more slowly and its breaches cluster too (p = 0.03). The scaled version has its lowest breach rate after turbulent periods in every setting. [Table](outputs/sensitivity.csv)

## Conclusion

1. Historical simulation over 250 days should not be the only VaR measure for this fund. It reacts late to a shock and keeps the shock for a year.
2. The volatility-scaled version is the better of the two. A volatility forecast that returns to its long-run average, such as GARCH, is the natural next candidate, because it addresses the remaining error.
3. A backtest report should state the order statistic in advance and show clustering and results by market state beside the count.

## Limits

This is one fund, one confidence level and a one-day horizon. Both methods are compared on the same history, and the p-values are not adjusted for the number of tests. At 99% there are few breaches, so the intervals by market state are wide. The tests do not measure the size of losses beyond VaR. This is a study of past prices and not investment advice.

## Files and reproduction

| | |
|---|---|
| [src/coverage.py](src/coverage.py) | Forecasts, backtests, market states, sensitivity |
| [src/figures.py](src/figures.py) | Figures and [every number on this page](outputs/readme_numbers.csv) |
| [reports/daily.md](reports/daily.md) | Stress test: how errors in the price feed change VaR and the breach count |
| [reports/monthly.md](reports/monthly.md) | Factor exposures of the fund |
| [reports/alerts.md](reports/alerts.md) | Steps to follow when a price check fires |

Python 3.12. Save the price history and the monthly [Fama-French factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) in `data/` under the names in [inputs.csv](data/inputs.csv), which also lists the file hashes. Later downloads contain more dates.

```sh
pip install -r requirements.txt
python src/risk.py
python src/validation.py
python src/coverage.py
python src/figures.py
python -m pytest
```
