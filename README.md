# Backtesting 99% Value at Risk on 16 years of fund returns

Value at Risk (VaR) at 99% is a daily loss limit that should be passed on about one day in a hundred. This project tests three ways to set it for the TSP S Fund, a US stock index fund for federal employees, and repeats the test on three other funds.

The standard method, historical simulation over 250 days, reacts late to a shock and keeps it for a year. Its breaches cluster in all four funds. Scaling by recent volatility removes most of the clustering but sets VaR too high after turbulent periods. A GARCH model, whose volatility forecast returns to a long-run level, has the expected number of breaches (47) and the lowest forecast loss for the S Fund.

<p align="center"><img src="outputs/simple_threshold.png" width="860" alt="Daily losses from 2011 to 2026 with historical-simulation VaR as a step line and 59 breaches as dots. The line stays at 9.8 percent for a year after March 2020"></p>

## Data

Daily share prices from January 2010 to December 18, 2026, published by the [Thrift Savings Plan](https://www.tsp.gov/data/fund-price-history.csv). There are 3,922 daily forecasts, starting on March 31, 2011.

The price checks find no duplicate or invalid prices, 34 trading days of the New York Stock Exchange without a fund price, and nine daily moves above 7%. All prices are kept.

## Methods

- **Historical simulation.** VaR for a day is the third-largest loss of the previous 250 days.
- **Volatility-scaled.** Each past loss is divided by the volatility forecast for its day. The third-largest scaled loss is multiplied by today's forecast. Volatility uses the RiskMetrics decay of 0.94, which was not tuned here.
- **GARCH.** The same scaling with volatility from a GARCH(1,1) model, refitted every month on all earlier days since 2010. One specification was run, with no tuning.
- **Tests.** Kupiec for the number of breaches, Christoffersen for clustering from one day to the next, and Diebold-Mariano for the difference in quantile loss, a score that rewards limits that are tight and rarely passed.
- **Market states.** Each day falls into one of three equal groups by the volatility of the 20 returns before it. The cut points use the full sample, so this is a diagnostic and could not be run in real time.

All forecasts use earlier days only, and the [tests](tests/test_risk.py) check this.

If days were independent, the next loss would exceed the third-largest of 250 with probability 3/251, or 1.2%. The expected number of breaches is therefore 47, slightly above the nominal 39.

## Results

| S Fund | Historical simulation | Volatility-scaled | GARCH |
|---|---:|---:|---:|
| Breaches (47 expected) | 59 | 41 | 47 |
| Kupiec test against 1.2% | p = 0.09 | p = 0.38 | p = 0.99 |
| Kupiec test against 1% | p = 0.003 | p = 0.78 | p = 0.23 |
| Breach rate on the day after a breach | 10.2% | 0% | 2.1% |
| Christoffersen test of independence | p < 0.001 | p = 0.35 | p = 0.59 |
| Average VaR | 3.63% | 3.51% | 3.32% |
| Quantile loss (basis points) | 5.43 | 4.37 | 4.23 |

For historical simulation, the number of breaches gives a mixed answer that depends on the benchmark rate. The timing is clearer: the breach rate is 10.2% on the day after a breach and 1.4% on other days.

### The 2020 crash

From February 24 to March 18, 2020, losses passed historical simulation on 9 of 18 trading days, and each of the other two methods on 2. Historical simulation then stays at 9.8% from March 19, 2020 to March 12, 2021, set by the single loss of March 18, 2020. The year 2021 has no breaches, and for its first ten weeks only a loss above 9.8% would have counted.

<p align="center"><img src="outputs/three_thresholds.png" width="860" alt="The three VaR forecasts from January 2020 to June 2021. The volatility-scaled forecast peaks at 21.8 percent and GARCH at 24.8 percent in March 2020. GARCH falls back faster"></p>

The other two rise within days and overshoot: the volatility-scaled forecast reaches 21.8% and GARCH 24.8%, while the largest loss in the whole file is 14.4%. GARCH comes down sooner. It is first below 6% on May 29, 2020, the volatility-scaled forecast on July 27.

### Market states

<p align="center"><img src="outputs/by_state.png" width="620" alt="Breach rates with 95 percent intervals after calm, middle and turbulent periods. Historical simulation: 0.9, 1.4 and 2.2 percent. Volatility-scaled: 1.5, 1.2 and 0.5 percent. GARCH: 1.5, 1.1 and 0.9 percent"></p>

The breach rate of historical simulation rises from 0.9% after calm periods to 2.2% after turbulent ones (p = 0.02 for equal rates). The volatility-scaled version shows the reverse, from 1.5% down to 0.5% (p = 0.02). Volatility tends to return to its average: over the next 20 days it is 29% higher after calm periods and 13% lower after turbulent ones. The scaled forecast assumes it stays where it is. GARCH does not, and its rates are closer together (1.5% to 0.9%, p = 0.35).

### Size of the improvement

The volatility-scaled version has a 19% lower quantile loss than historical simulation (p = 0.04). The weeks from February 20 to March 31, 2020 supply 51% of this gain. Without them the reduction is 11% (p = 0.004). GARCH lowers the loss by another 3% (p = 0.02), about the same with and without those weeks.

### Other funds

| Fund | Method | Breaches (47 expected) | Rate on the day after a breach | Christoffersen | Calm to turbulent | Equal rates | Quantile loss |
|---|---|---:|---:|---:|---:|---:|---:|
| C Fund, large US stocks | Historical simulation | 56 | 12.5% | p < 0.001 | 0.8% to 2.5% | p < 0.001 | 4.64 |
| | Volatility-scaled | 50 | 8.0% | p = 0.004 | 2.4% to 0.5% | p < 0.001 | 3.88 |
| | GARCH | 43 | 4.7% | p = 0.09 | 1.8% to 0.6% | p = 0.008 | 3.65 |
| I Fund, international stocks | Historical simulation | 53 | 13.2% | p < 0.001 | 0.9% to 2.1% | p = 0.01 | 4.56 |
| | Volatility-scaled | 46 | 2.2% | p = 0.57 | 1.8% to 0.7% | p = 0.04 | 3.84 |
| | GARCH | 46 | 2.2% | p = 0.57 | 1.7% to 0.8% | p = 0.09 | 3.70 |
| F Fund, US bonds | Historical simulation | 54 | 11.1% | p < 0.001 | 1.0% to 1.7% | p = 0.29 | 0.95 |
| | Volatility-scaled | 45 | 2.2% | p = 0.55 | 1.5% to 0.9% | p = 0.43 | 0.86 |
| | GARCH | 50 | 2.0% | p = 0.67 | 1.4% to 1.1% | p = 0.72 | 0.86 |

The clustering of historical simulation appears in every fund. For the C Fund, GARCH narrows the gap between market states but does not close it.

### Sensitivity

The verdict on the breach count depends on which loss represents the worst 1%.

| Historical simulation, S Fund | Breaches | Expected | Kupiec against 1% | Christoffersen |
|---|---:|---:|---:|---:|
| Third-largest loss | 59 | 47 | p = 0.003 | p < 0.001 |
| Second-largest loss | 39 | 31 | p = 0.97 | p < 0.001 |
| Interpolated quantile | 65 | 47 to 63 | p < 0.001 | p < 0.001 |

With the second-largest loss the count matches the nominal 1%. Breaches cluster under all three rules, so a backtest should state the rule in advance and report clustering beside the count.

With a 500-day window, historical simulation still clusters (p = 0.001). With a decay of 0.97 the volatility-scaled version reacts more slowly and its breaches cluster too (p = 0.03). It has its lowest breach rate after turbulent periods in every setting. [Table](outputs/sensitivity.csv)

## Limitations

- All methods are compared on the same history, and the p-values are not adjusted for the number of tests.
- The three stock funds move together, so they are not independent confirmations.
- At 99% there are few breaches, so the intervals by market state are wide.
- The study covers a one-day horizon and does not measure the size of losses beyond VaR.

## Side studies

- [Errors in the price feed](reports/daily.md): what frozen prices, missing dates and a unit error do to VaR.
- [Factor exposures of the fund](reports/monthly.md): market, size and value loadings and their change over time.

## Reproduce

Python 3.12. Save the price history and the monthly [Fama-French factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) in `data/` under the names in [inputs.csv](data/inputs.csv), which also lists the file hashes. Later downloads contain more dates.

```sh
pip install -r requirements.txt
python src/risk.py
python src/validation.py
python src/coverage.py
python src/figures.py
python -m pytest
```

[Every number on this page](outputs/readme_numbers.csv) · [Daily forecasts](outputs/forecasts.csv) · [Four funds](outputs/funds.csv) · [GARCH estimates](outputs/garch_fits.csv)
