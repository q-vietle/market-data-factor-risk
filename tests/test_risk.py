import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import coverage  # noqa: E402
import risk  # noqa: E402

DATES = pd.bdate_range("2025-01-06", periods=8)
CLEAN = pd.Series(np.arange(100.0, 108.0), index=DATES)
DAY = DATES[4]
FAULTS = {
    "duplicate date": pd.concat([CLEAN, CLEAN.loc[[DAY]]]),
    "calendar gap": CLEAN.drop(DAY),
    "invalid price": CLEAN.mask(CLEAN.index == DAY, 0),
    "unchanged 3 returns": CLEAN.mask((CLEAN.index >= DATES[2]) & (CLEAN.index <= DAY), 101.0),
    "absolute move over 7%": CLEAN.mask(CLEAN.index == DAY, 1050.0),
    "off calendar": pd.concat([CLEAN, pd.Series([104.0], index=[DAY + pd.Timedelta(days=1)])]),
}


def test_clean_prices_raise_no_flag():
    assert risk.flags(CLEAN, DATES).empty


@pytest.mark.parametrize("rule", FAULTS)
def test_each_fault_is_flagged(rule):
    assert rule in set(risk.flags(FAULTS[rule], DATES).rule)


def test_kupiec_known_value():
    # 250 days with 4 breaches at 1%: likelihood ratio 0.769
    hits = np.zeros(250, bool)
    hits[:4] = True
    assert coverage.kupiec(hits)[0] == pytest.approx(0.769, abs=5e-4)
    assert coverage.kupiec(np.zeros(250, bool))[0] == pytest.approx(-2 * 250 * np.log(0.99))


def test_christoffersen_sees_clusters():
    spread = np.zeros(1000, bool)
    spread[::100] = True
    cluster = np.zeros(1000, bool)
    cluster[500:510] = True
    assert coverage.christoffersen(spread)[1] > 0.5
    assert coverage.christoffersen(cluster)[1] < 1e-6


def test_worst_picks_the_rank_from_earlier_days_only():
    values = pd.Series([5.0, 1.0, 4.0, 2.0, 100.0, 3.0])
    assert coverage.worst(values, 1, window=4).iloc[4] == 5
    assert coverage.worst(values, 2, window=4).iloc[4] == 4
    assert coverage.worst(values, 2, window=4).iloc[5] == 4
    assert coverage.worst(values, 1, window=4).iloc[:4].isna().all()


def test_third_worst_of_250_equals_the_rounded_up_99_percent_quantile():
    loss = pd.Series(np.random.default_rng(0).standard_t(4, 600))
    quantile = loss.shift(1).rolling(250).quantile(0.99, interpolation="higher")
    pd.testing.assert_series_equal(coverage.worst(loss, 3), quantile)


def test_design_rate_for_independent_days():
    # The next of 251 exchangeable losses is among the three largest with probability 3 / 251.
    draws = np.random.default_rng(1).standard_t(4, (40_000, 251))
    hits = draws[:, -1] > np.partition(draws[:, :-1], -3, axis=1)[:, -3]
    assert hits.mean() == pytest.approx(3 / 251, abs=4 * np.sqrt(0.012 / 40_000))


def test_equal_rates():
    assert coverage.equal_rates([10, 10, 10], [1000, 1000, 1000]) == pytest.approx(1)
    assert coverage.equal_rates([2, 10, 30], [1000, 1000, 1000]) < 0.001


def test_market_state_ignores_the_day_itself():
    loss = pd.Series(np.random.default_rng(2).normal(size=300), pd.bdate_range("2020-01-01", periods=300))
    shocked = loss.copy()
    shocked.iloc[100] = 50
    days = loss.index[30:]
    base, new = (coverage.market_state(x, days)[0] for x in (loss, shocked))
    assert base.loc[loss.index[100]] == new.loc[loss.index[100]]
    assert new.loc[loss.index[101]] > base.loc[loss.index[101]]


def test_diebold_mariano():
    noise = np.random.default_rng(3).normal(size=2000)
    assert coverage.dm_test(noise - noise.mean()) == pytest.approx(1)
    assert coverage.dm_test(noise + 0.2) < 0.001


def test_garch_variance_matches_the_recursion():
    r2 = np.random.default_rng(4).normal(size=50) ** 2
    var = [1.5]
    for x in r2:
        var.append(0.1 + 0.08 * x + 0.9 * var[-1])
    assert coverage.garch_path(r2, 0.1, 0.08, 0.9, 1.5) == pytest.approx(np.array(var))


def test_garch_fit_recovers_known_values():
    rng = np.random.default_rng(5)
    r2, var = np.empty(20_000), 1.0
    for t in range(len(r2)):
        r2[t] = var * rng.normal() ** 2
        var = 0.05 + 0.10 * r2[t] + 0.85 * var
    _, alpha, beta, long_run = coverage.fit_garch(r2)
    assert alpha == pytest.approx(0.10, abs=0.02) and beta == pytest.approx(0.85, abs=0.03) and long_run == pytest.approx(1, abs=0.1)


def test_garch_threshold_uses_only_earlier_losses():
    loss = pd.Series(np.random.default_rng(6).standard_t(5, 420) / 100, pd.bdate_range("2020-01-01", periods=420))
    shocked = loss.copy()
    shocked.iloc[380] = 0.30
    days = loss.index[320:]
    base, new = (coverage.garch_threshold(x, days)[0] for x in (loss, shocked))
    pd.testing.assert_series_equal(base.iloc[:61], new.iloc[:61])
    assert new.iloc[61] > base.iloc[61]


@pytest.mark.skipif(not (ROOT / "data/fund-price-history.csv").exists(), reason="price file not downloaded")
def test_threshold_uses_only_earlier_losses():
    loss = -risk.load_prices().pct_change(fill_method=None).dropna().iloc[:600]
    base = coverage.thresholds(loss)
    shocked = loss.copy()
    shocked.iloc[500] = 0.30
    new = coverage.thresholds(shocked)
    columns = ["simple", "volatility_scaled"]
    pd.testing.assert_frame_equal(base[columns].iloc[:501], new[columns].iloc[:501])
    assert new.volatility_scaled.iloc[501] > base.volatility_scaled.iloc[501]
