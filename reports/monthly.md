# Monthly S Fund factor attribution

**The market loading changed less than the size loading.** The three-factor model's size beta increased from 0.566 to 0.757 in the later interval. Treat the full-period exposure as a historical average when discussing later returns.

## Matched monthly returns

Use the last observed S Fund price in each complete calendar month, calculate simple returns and subtract the matching risk-free return. Convert the Kenneth French file from percent to decimals before joining. February 2010 through October 2026 supplies 201 common months. No perturbed prices enter this analysis. Intercept estimates and their HAC standard errors below are monthly percentages. Betas are unitless.

| Model | Alpha | Alpha SE | Market beta (SE) | Size beta (SE) | Value beta (SE) | Adjusted R² |
|---|---:|---:|---:|---:|---:|---:|
| CAPM | −0.293% | 0.119% | 1.175 (0.037) | — | — | 0.886 |
| Three factors | −0.102% | 0.065% | 1.051 (0.020) | 0.635 (0.028) | 0.058 (0.028) | 0.970 |

Use three HAC lags. The full-period alpha interval crosses zero for the three-factor fit. A negative single-factor intercept can reflect omitted exposure.

## Chronological stability check

Fit on February 2010 through October 2021 (141 months). Keep the slopes and intercept fixed to explain returns in November 2021 through October 2026 (60 months). Refit separately on those 60 months only to measure changes. This is a retrospective stability check following full-sample exploration. Contemporaneous factors would be unavailable for an advance trading forecast.

| Exposure | Earlier beta (SE) | Later beta (SE) | Change |
|---|---:|---:|---:|
| CAPM market | 1.184 (0.044) | 1.150 (0.064) | −0.034 |
| Three-factor market | 1.067 (0.026) | 1.039 (0.028) | −0.028 |
| Size | 0.566 (0.024) | 0.757 (0.050) | +0.191 |
| Value | 0.033 (0.041) | 0.100 (0.033) | +0.068 |

Frozen-coefficient monthly RMSE was 2.33% for CAPM and 1.25% for three factors. Monitor the size loading when refreshing attribution. Differences are descriptive and rounded from unrounded fits.

[Estimates and confidence intervals](../outputs/coefficients.csv) · [Stability and later RMSE](../outputs/stability.csv) · [Matched inputs](../outputs/monthly.csv)
