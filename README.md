# Can you trust a 99% loss threshold?

A common risk limit says: on 99 days out of 100 the loss will not be larger than this. Sixteen years of daily prices of a real US retirement fund, the TSP S Fund, show whether it keeps that promise.

<p align="center"><img src="outputs/simple_threshold.png" width="860" alt="Daily losses, the 250-day threshold as a step line, and dots on the 59 days it was passed"></p>

The usual way to set it is to take the worst 1% of the past 250 days. It should have been passed on 39 of 3,922 days. It was passed on **59** (p = 0.003), and after a breach another one followed the next day 10% of the time.

But look at the line, not just the dots.

## The year the limit stood still

From 19 March 2020 the limit is 9.81% every day for a year. That is one number, the loss of 18 March 2020. Then it falls to 3.8% within a week, although nothing happened in the market that week. March 2020 had simply dropped out of the 250-day window.

2021 shows no breaches at all, which looks like a good year for the method. It is not. For the first months a loss had to be larger than 9.8% to count.

## Fast memory, slow limit

The size of a market move is a good hint about the next few weeks and useless after three months. A limit that weighs 250 days equally ignores this.

The usual remedy scales past losses by the volatility of their day and multiplies by today's. Here are both limits through 2020:

<p align="center"><img src="outputs/two_thresholds.png" width="860" alt="Simple threshold flat at 9.8 percent for a year; scaled threshold rises to 22 percent and falls back within months"></p>

In total the scaled limit does well: 41 breaches against 39 expected, no clusters, and a slightly lower limit on average.

## The total hides two errors

A limit should hold in every kind of market. Here the days are split by how turbulent the 20 days before had been.

<p align="center"><img src="outputs/by_state.png" width="560" alt="Breach rates by market state: simple 0.9, 1.4, 2.2 percent; scaled 1.6, 1.1, 0.5 percent"></p>

It is too loose after calm and too strict after storms, and the two cancel out (p = 0.02 for a difference between the three). The reason is that volatility drifts back to the middle: after calm periods it rises by more than a quarter, after storms it falls by an eighth. The scaled limit assumes tomorrow will be like today.

Mixing today's volatility with the past year's average does not solve it. The three states become more even, but the total gets much worse, with 51 to 57 breaches for 37 expected.

## What I would tell a risk desk

- **Do not use the simple 250-day limit alone.** It is late when a storm starts and frozen for a year afterwards.
- **The scaled limit is better, not right.** Its forecast loss is 19% lower (p = 0.04). It will still be surprised by shocks out of a calm market, and in March 2020 it asked for 21.8%, far above the worst loss in the file (14.4%).
- **Never judge a limit by its breach count alone.** Take a copy of the prices with one in every 70 written in cents instead of dollars. The average limit rises from 3.6% to 94%, and breaches *fall* from 59 to 45. [Details](reports/daily.md)

This is one fund and one level, and both methods were compared on the same history. Counting breaches also says nothing about how deep the losses go. It is a study of past prices, not investment advice.

<details>
<summary><b>Numbers, a side study, files and how to run it</b></summary>

| 99% threshold | Breaches (39 expected) | Right number? | Independent? | Breach the day after one | Forecast loss |
|---|---:|---|---|---:|---:|
| Simple: worst 1% of the last 250 days | 59 | No (p = 0.003) | No (p < 0.001) | 10.2% | 5.43 |
| Volatility-scaled | 41 | Yes (p = 0.78) | Yes (p = 0.35) | 0.0% | 4.37 |

Kupiec test for the number, Christoffersen test for clustering, quantile loss in basis points compared with a Diebold-Mariano test. Each forecast uses earlier days only, and a test confirms it. The volatility decay is the standard RiskMetrics 0.94, not tuned here.

**What drives the fund.** Over 201 months the market alone explains 89% of monthly variation, and size and value bring it to 97%. The tilt to small companies rose from 0.57 before November 2021 to 0.76 after. [Details](reports/monthly.md)

[Coverage tests](outputs/coverage.csv) · [Breaches by year](outputs/coverage_by_year.csv) · [Code](src/coverage.py) · [Tests](tests/test_risk.py) · [What to do when an alert fires](reports/alerts.md)

Python 3.12. Download the [TSP price history](https://www.tsp.gov/data/fund-price-history.csv) and the monthly [Fama-French factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) (CSV zip) into `data/`, with the names in [inputs.csv](data/inputs.csv). That file holds the hashes of the versions used here; later downloads contain more dates.

```sh
pip install -r requirements.txt
python src/risk.py
python src/validation.py
python src/coverage.py
python -m pytest
```

</details>
