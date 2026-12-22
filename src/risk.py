"""Retrospective risk study on one S Fund share. No live inputs."""
from pathlib import Path
import re
import zipfile
import numpy as np
import pandas as pd
import exchange_calendars as xc
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
WINDOW = 250


def flags(prices, sessions):
    rows = []
    def record(idx, rule, action):
        rows.extend((date,rule,action) for date in idx.unique())
    record(prices.index[prices.index.duplicated()], "duplicate date", "hold")
    record(sessions.difference(prices.index), "calendar gap", "verify calendar")
    record(prices.index.difference(sessions), "off calendar", "verify calendar")
    bad = ~np.isfinite(prices) | (prices<=0)
    record(prices.index[bad], "invalid price", "hold")
    p = prices[~prices.index.duplicated(keep=False) & ~bad].sort_index()
    record(p.index[p.diff().eq(0).rolling(3).sum()==3], "unchanged 3 returns", "check feed")
    record(p.index[p.pct_change(fill_method=None).abs()>.07], "absolute move over 7%", "verify move")
    return pd.DataFrame(rows,columns=["date","rule","action"]).sort_values(["date","rule"])


def backtest(p):
    r = p.pct_change(fill_method=None)
    loss = -r
    v = loss.shift(1).rolling(WINDOW).quantile(.99,interpolation="higher")
    out = pd.DataFrame({"price":p,"return":r,"loss":loss,"VaR99":v}).dropna()
    out["breach"] = out.loss>out.VaR99
    return out


def models(p):
    with zipfile.ZipFile(ROOT/"data/F-F_Research_Data_Factors_CSV.zip") as f:
        lines = f.read(f.namelist()[0]).decode("latin1").splitlines()
    parts = [line.split(",") for line in lines if re.match(r"^\d{6},",line)]
    ff = pd.DataFrame(parts,columns=["month","Mkt-RF","SMB","HML","RF"]).set_index("month").astype(float)
    assert ff.index.is_unique and ff.min().min()>-90
    # Exclude the final potentially partial month, then align by calendar month.
    prices = p.groupby(p.index.to_period("M")).last().iloc[:-1]
    assert prices.index.equals(pd.period_range(prices.index.min(),prices.index.max(),freq="M"))
    returns = prices.pct_change(fill_method=None).dropna()
    returns.index = returns.index.strftime("%Y%m")
    frame = (ff/100).join(returns.rename("fund"),how="inner")
    assert frame.index.equals(returns.index[returns.index<=ff.index.max()])
    frame["excess"] = frame.fund-frame.RF
    result = []
    for name,terms in [("CAPM",["Mkt-RF"]),("FF3",["Mkt-RF","SMB","HML"])]:
        m = sm.OLS(frame.excess,sm.add_constant(frame[terms])).fit(cov_type="HAC",cov_kwds={"maxlags":3})
        frame[name+"_residual"] = m.resid
        for term in m.params.index:
            result.append([name,term,m.params[term],m.bse[term],*m.conf_int().loc[term],
                           m.rsquared_adj,np.std(m.resid,ddof=1),len(frame)])
    table = pd.DataFrame(result,columns=["model","term","estimate","HAC_SE","low","high","adj_R2","resid_sd","months"])
    table.to_csv(OUT/"coefficients.csv",index=False)
    frame.to_csv(OUT/"monthly.csv")
    print(frame.index[[0,-1]],table.to_string(index=False))


def load_prices():
    p = pd.read_csv(ROOT/"data/fund-price-history.csv",usecols=["Date","S Fund"]).dropna(how="all")
    return p.set_index(pd.to_datetime(p.Date))["S Fund"].sort_index().loc["2010":]


def main():
    p = load_prices()
    sessions = xc.get_calendar("XNYS",start="2009-12-01",end="2026-12-31").sessions_in_range("2010-01-01",p.index.max())
    issues = flags(p,sessions)
    issues.to_csv(OUT/"daily_alerts.csv",index=False)
    print(issues.rule.value_counts())
    if issues.action.eq("hold").any():
        raise ValueError("Resolve duplicate or invalid prices before computing risk")
    bt = backtest(p)
    # A one-day price shock cannot change the forecast made before that day.
    shocked = p.copy()
    shocked.iloc[550] *= .5
    assert backtest(shocked).loc[p.index[550],"VaR99"] == bt.loc[p.index[550],"VaR99"]
    assert np.isclose(bt.VaR99.iloc[0],np.sort(-p.pct_change().iloc[1:251])[247])
    bt.to_csv(OUT/"daily_backtest.csv")
    by_year = bt.groupby(bt.index.year).breach.agg(["size","sum","mean"])
    by_year.to_csv(OUT/"annual_breaches.csv")
    print(len(bt),bt.breach.sum(),bt.breach.mean())
    fig,ax = plt.subplots(figsize=(11,4.4),layout="constrained")
    ax.plot(bt.index,100*bt.VaR99,color="#006B66",label="Prior 250 observations")
    hits = bt[bt.breach]
    ax.scatter(hits.index,100*hits.loss,color="#AE4426",s=18,label="Realized loss above VaR")
    ax.set(title="S Fund   /   Historical 99% loss threshold",ylabel="Loss per pricing interval (%)")
    ax.spines[["right","top"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(OUT/"breaches.png",dpi=160)
    models(p)


if __name__ == "__main__":
    main()
