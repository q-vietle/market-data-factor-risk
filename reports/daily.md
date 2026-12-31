# Errors in the price feed

How much do common errors in a price feed change a VaR estimate, and do simple checks find them? This study damages a copy of the S Fund prices on purpose and compares VaR before and after. It uses historical simulation over 250 days, 3,982 forecasts from January 2011 to December 18, 2026.

## Method

After the first 300 prices, three errors are repeated every 70 days: three frozen prices, a missing date, and one price recorded in cents instead of dollars. This is far more frequent than in a real feed. The aim is to see how VaR fails, so the results do not estimate a real error rate. Days missing from the damaged copy are left out of the comparison.

Six checks run on the prices: duplicate dates, invalid prices, missing dates, extra dates, three unchanged returns in a row and moves above 7%.

## Results

| Error | Days compared | Average VaR, clean | Average VaR, damaged | Forecasts changed | Largest change (basis points) |
|---|---:|---:|---:|---:|---:|
| Frozen prices | 3,982 | 3.63% | 3.76% | 1,752 | 127 |
| Missing dates | 3,926 | 3.63% | 3.65% | 232 | 374 |
| Cents for dollars | 3,982 | 3.63% | 93.55% | 3,891 | 9,732 |
| All three | 3,926 | 3.63% | 93.55% | 3,836 | 9,732 |

The return to dollars after a price in cents looks like a loss of 99%, and a few of these fill the largest losses of the window. With all three errors the number of breaches falls from 58 to 45 while the forecasts become useless. A low breach count alone is therefore not a sign of a good model.

The checks find all 224 affected dates. They also flag 11 of the 4,009 other dates (0.3%), which include real market moves.

On the original prices the checks flag 34 trading days without a fund price and nine moves above 7%. A large move that agrees with the source stays in the data.

[Damaged series](../outputs/historical_copy_injections.csv) · [Checks](../outputs/alert_performance.csv) · [Effect on VaR](../outputs/var_impact.csv) · [Tests](../tests/test_risk.py)
