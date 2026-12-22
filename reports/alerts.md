# Alert triage exercise

Each rule is checked against a known fault in the [unit tests](../tests/test_risk.py). One wrong price causes two flags, the jump and the return to normal. Count them as one incident.

| Signal | First action | Release condition |
|---|---|---|
| Missing, non-finite or nonpositive price | Hold the risk run and retrieve the source record | Replacement agrees with source and prior valuation date |
| Duplicate date | Compare versions and timestamps | Document one authoritative observation |
| Missing or extra session | Compare the fund calendar with the reference exchange | Record closure or obtain the omitted price |
| Three unchanged returns | Verify the feed and precision | Confirm quoted levels or replace stale values |
| Move greater than 7% | Compare with source and nearby prices | Retain a verified shock or correct the feed and rerun |
| VaR exceedance | Review exposure and volatility in the preceding window | Record the loss, threshold, follow-up and affected report dates |

Record the input hash, date, source value, rule, reviewer, decision and rerun time. Recompute all affected rolling windows after a correction. A large verified loss stays in the backtest.
