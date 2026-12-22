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
