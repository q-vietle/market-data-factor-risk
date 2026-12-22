# Can you trust a 99% loss threshold?

**Not the simple one.** For a US small-cap retirement fund, a common 99% daily loss threshold was passed on 59 of 3,922 days when 39 were expected (p = 0.003). Worse, the breaches came in clusters. **Scaling the threshold by recent volatility fixed both problems**: 41 breaches, no clustering, and a slightly tighter threshold on average.

![Breaches per year against the expected number](outputs/coverage.png)

| 99% threshold | Breaches (39 expected) | Right number? | Independent? | Chance of a breach the day after one | Forecast loss |
|---|---:|---|---|---:|---:|
| Simple: worst 1% of the last 250 days | 59 | No (p = 0.003) | No (p < 0.001) | 10.2% | 5.43 |
| Volatility-scaled | 41 | Yes (p = 0.78) | Yes (p = 0.35) | 0.0% | 4.37 |

Forecast loss is the quantile loss in basis points; lower is better. The improvement is 19% (Diebold-Mariano p = 0.04).

## Why it matters

A risk limit is most useful when markets turn. The simple threshold looks back 250 days with equal weight, so it stays low when volatility jumps. It was passed nine times in 2020 and eight in each of 2018 and 2022, but not once in 2017, 2021 or 2023. The scaled version never had more than four breaches in a year.

## How I tested it

- **Real prices:** the TSP S Fund, January 2010 to December 18, 2026.
- **No peeking:** each forecast uses only earlier days. A test changes one day's loss and confirms that no forecast up to that day moves.
- **Kupiec test** for the number of breaches and **Christoffersen test** for clustering.
- **No tuning:** the volatility decay is the standard RiskMetrics value, 0.94, not one chosen to look good here.

## Two related checks

**Bad data can hide risk.** I damaged a copy of the real prices with known faults. One price quoted in cents instead of dollars every 70 days raised the average threshold from 3.6% to 94%, and the breach count *fell* from 59 to 45. A low breach count alone does not mean a model works. [Details](reports/daily.md) · [What to do when an alert fires](reports/alerts.md)

**What drives the fund.** Against the Fama-French factors over 201 months, market exposure alone explains 89% of monthly variation; adding size and value explains 97%. The fund's tilt to small companies rose from 0.57 before November 2021 to 0.76 after. [Details](reports/monthly.md)

## Limits

One fund and one confidence level. The two methods were compared on the same history, so a new fund or period would be the real test. Passing a coverage test does not show how large losses are beyond the threshold. This is a study of past prices, not investment advice.

## Files

[Coverage tests](outputs/coverage.csv) · [Breaches by year](outputs/coverage_by_year.csv) · [Factor estimates](outputs/coefficients.csv) · [Code](src/coverage.py) · [Tests](tests/test_risk.py)

## Run it

Python 3.12. Download the [TSP price history](https://www.tsp.gov/data/fund-price-history.csv) and the monthly [Fama-French factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) (CSV zip) into `data/`, with the names in [inputs.csv](data/inputs.csv). That file holds the hashes of the versions used here; later downloads contain more dates.

```sh
pip install -r requirements.txt
python src/risk.py
python src/validation.py
python src/coverage.py
python -m pytest
```
