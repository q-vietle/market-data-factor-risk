# Factor exposures of the S Fund

Which risks drive the monthly returns of the fund, and are they stable? The fund holds small and mid-size US stocks, so it should load on the market and on size.

## Data and method

Monthly returns from the last price of each month, minus the risk-free rate, for 201 months from February 2010 to October 2026. The factors come from the [Kenneth French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). The models are linear regressions with HAC standard errors (three lags).

## Results

| Model | Monthly alpha (SE) | Market (SE) | Size (SE) | Value (SE) | Adjusted R² |
|---|---:|---:|---:|---:|---:|
| Market only | -0.29% (0.12%) | 1.17 (0.04) | | | 0.89 |
| Three factors | -0.10% (0.07%) | 1.05 (0.02) | 0.64 (0.03) | 0.06 (0.03) | 0.97 |

The negative alpha of the market model shrinks once size and value are included, and its interval then covers zero.

To check stability, the models are fitted on the first 141 months (to October 2021) and again on the last 60.

| Exposure | To October 2021 (SE) | From November 2021 (SE) | Change |
|---|---:|---:|---:|
| Market, market-only model | 1.18 (0.04) | 1.15 (0.06) | -0.03 |
| Market, three factors | 1.07 (0.03) | 1.04 (0.03) | -0.03 |
| Size | 0.57 (0.02) | 0.76 (0.05) | +0.19 |
| Value | 0.03 (0.04) | 0.10 (0.03) | +0.07 |

The market exposure barely changes, while the size exposure rises. An average over the full period therefore understates the recent size exposure. With coefficients from the first period, the typical monthly error in the last 60 months is 2.3% for the market model and 1.2% for three factors.

These regressions explain returns with factors from the same month. They do not forecast.

[Estimates](../outputs/coefficients.csv) · [Stability](../outputs/stability.csv) · [Monthly data](../outputs/monthly.csv)
