"""Controlled feed contamination and separate out-of-time factor diagnostics."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from risk import flags, backtest, OUT


def evaluate(clean, experiment, mode='all'):
    # The input calendar is the pristine feed here. A detector may see a gap but never its price.
    dates=clean.index
    altered=clean.copy()
    truth={}
    # Incidents separated to avoid overlapping detection windows.
    for i in range(300,len(clean)-41,70):
        if mode in ("all","stale"):
            altered.iloc[i:i+3]=clean.iloc[i-1]
            truth[dates[i+2]]="unchanged 3 returns"
        if mode in ("all","missing"):
            truth[dates[i+20]]="calendar gap"
        if mode not in ("all","units"):
            continue
        # A feed expressed in cents for one day creates a reversal on the next record.
        altered.iloc[i+40]*=100
        for k in (40,41):
            truth[dates[i+k]]="absolute move over 7%"
    altered=altered.drop([k for k,v in truth.items() if v=="calendar gap"])
    alerts=flags(altered,dates)
    table=pd.DataFrame({"clean":clean,"observed":altered},index=dates)
    table["expected"]=table.index.map(truth).fillna("none")
    table["alerts"]=alerts.groupby("date").rule.agg("|".join).reindex(dates,fill_value="")
    table["detected"]=[t in x.split("|") for t,x in zip(table.expected,table.alerts)]
    table["false_alert"]=(table.expected=="none") & table.alerts.ne("")
    b=backtest(clean)
    dirty=backtest(altered)
    table["clean_VaR"]=b.VaR99
    table["dirty_VaR"]=dirty.VaR99
    table["delta_bp"]=10000*(table.dirty_VaR-table.clean_VaR)
    if mode=="all": table.to_csv(OUT/f"{experiment}_injections.csv",float_format="%.10g",index_label="date")
    # Score each actionable date once. An unchanged run alerts only on its third return.
    rows=[]
    for rule,g in table.groupby("expected"):
        rows.append(dict(experiment=experiment,rule=rule,n=len(g),hits=int(g.detected.sum()),
                         false_alarms=int(g.false_alert.sum()),fraction=g.false_alert.mean() if rule=="none" else g.detected.mean()))
    paired=table.dropna(subset=["delta_bp"])
    metrics=dict(experiment=experiment,mode=mode,comparable_dates=len(paired),
        clean_mean_pct=100*paired.clean_VaR.mean(),dirty_mean_pct=100*paired.dirty_VaR.mean(),
        changed=int((paired.delta_bp.abs()>1e-7).sum()),max_abs_bp=paired.delta_bp.abs().max(),
        clean_breaches=int(b.breach.reindex(paired.index).sum()),dirty_breaches=int(dirty.breach.reindex(paired.index).sum()))
    assert table[table.expected!="none"].detected.all()
    assert not paired.empty and metrics["changed"]>0
    return rows,metrics


def fit(frame,cols):
    return sm.OLS(frame.excess,sm.add_constant(frame[cols])).fit(cov_type="HAC",cov_kwds={"maxlags":3})


def stability():
    d=pd.read_csv(OUT/"monthly.csv",index_col="month")
    # Reserve the final 60 months as a chronological diagnostic after the descriptive fit.
    train,test=d.iloc[:-60],d.iloc[-60:]
    assert train.index.max()<test.index.min()
    results=[]
    for model,cols in [("CAPM",["Mkt-RF"]),("FF3",["Mkt-RF","SMB","HML"])]:
        a,b=fit(train,cols),fit(test,cols)
        forecast=a.predict(sm.add_constant(test[cols]))
        errors=test.excess-forecast
        for k in a.params.index:
            results.append(dict(model=model,term=k,train_first=train.index[0],train_last=train.index[-1],
                test_first=test.index[0],test_last=test.index[-1],n_fit=len(train),n_test=len(test),
                fit=a.params[k],fit_se=a.bse[k],later=b.params[k],later_se=b.bse[k],
                shift=b.params[k]-a.params[k],later_rmse=np.sqrt(np.mean(errors**2))))
    return pd.DataFrame(results)


if __name__=="__main__":
    real=pd.read_csv(OUT/"daily_backtest.csv",index_col=0,parse_dates=True).price
    # Add the warm-up so the paired clean forecasts reconcile exactly.
    from risk import load_prices
    full=load_prices()
    assert np.allclose(full.loc[real.index],real)
    scores,impacts=[],[]
    rows,m=evaluate(full,"historical_copy")
    scores.extend(rows)
    impacts.append(m)
    for mode in ["stale","missing","units"]:
        _,one=evaluate(full,"historical_copy",mode)
        impacts.append(one)
    for name,df in [("alert_performance",pd.DataFrame(scores)),("var_impact",pd.DataFrame(impacts)),
                    ("stability",stability())]:
        df.to_csv(OUT/(name+".csv"),float_format="%.10g",index=False)
        print(df.round(6).to_string(index=False))
