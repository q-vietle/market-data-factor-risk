"""Backtest of one-day 99% Value at Risk: historical simulation and a volatility-scaled version.

Writes coverage tests, the effect of the order statistic, results by market state and a sensitivity table.
"""
import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import beta, chi2

from risk import OUT, WINDOW, load_prices

LEVEL = 0.01
DECAY = 0.94  # RiskMetrics daily value, fixed in advance rather than tuned here
STATE_WINDOW = 20
# The six weeks around the March 2020 crash, left out in one comparison.
CRASH = ("2020-02-20", "2020-03-31")


def loglik(k, n, p):
    return xlogy(k, p) + xlogy(n - k, 1 - p)


def kupiec(hits, level=LEVEL):
    """Do losses pass the threshold as often as they should?"""
    n, k = len(hits), int(np.sum(hits))
    lr = 2 * (loglik(k, n, k / n) - loglik(k, n, level))
    return lr, chi2.sf(lr, 1)


def christoffersen(hits):
    """Does a breach today make a breach tomorrow more likely?"""
    a, b = np.asarray(hits[:-1], int), np.asarray(hits[1:], int)
    n = np.array([[np.sum((a == i) & (b == j)) for j in (0, 1)] for i in (0, 1)])
    p = n[:, 1].sum() / n.sum()
    after = [n[i, 1] / max(n[i].sum(), 1) for i in (0, 1)]
    lr = 2 * (sum(loglik(n[i, 1], n[i].sum(), after[i]) for i in (0, 1)) - loglik(n[:, 1].sum(), n.sum(), p))
    return lr, chi2.sf(lr, 1), after


def volatility(loss, decay=DECAY):
    """Volatility for day t from squared returns before t, started on the first 60 days."""
    r2 = loss.to_numpy() ** 2
    var = np.full(len(r2), np.nan)
    var[60] = np.nanmean(r2[:60])
    for t in range(61, len(r2)):
        var[t] = decay * var[t - 1] + (1 - decay) * r2[t - 1]
    return pd.Series(np.sqrt(var), loss.index)


def worst(values, rank, window=WINDOW):
    """The rank-th largest of the previous ``window`` values. Day t itself is not used."""
    return values.shift(1).rolling(window).apply(lambda a: np.partition(a, -rank)[-rank], raw=True)


def thresholds(loss, rank=3, window=WINDOW, decay=DECAY):
    """Both forecasts for day t use losses up to day t - 1 only. Rank 3 of 250 is the 99% quantile, rounded up."""
    sigma = volatility(loss, decay)
    return pd.DataFrame({"loss": loss, "simple": worst(loss, rank, window),
                         "volatility_scaled": worst(loss / sigma, rank, window) * sigma})


def evaluate(d, model):
    hits = (d.loss > d[model]).to_numpy()
    uc, p_uc = kupiec(hits)
    ind, p_ind, after = christoffersen(hits)
    # Quantile loss: lower is better, rewards thresholds that are tight and rarely passed.
    score = np.where(hits, 1 - LEVEL, -LEVEL) * (d.loss - d[model])
    return score, dict(
        model=model, days=len(d), breaches=int(hits.sum()), expected=LEVEL * len(d), breach_rate=hits.mean(),
        kupiec_p=p_uc, christoffersen_p=p_ind, joint_p=chi2.sf(uc + ind, 2), rate_after_quiet_day=after[0],
        rate_after_breach=after[1], worst_year=int(pd.Series(hits, d.index).groupby(d.index.year).sum().max()),
        mean_threshold_pct=100 * d[model].mean(), quantile_loss_bp=1e4 * score.mean())


def dm_test(diff, lags=10):
    """Two-sided Diebold-Mariano p-value for a mean loss difference of zero, with a HAC variance."""
    diff = np.asarray(diff)
    c = diff - diff.mean()
    lrv = c @ c / len(c) + 2 * sum((1 - k / (lags + 1)) * (c[k:] @ c[:-k]) / len(c) for k in range(1, lags + 1))
    return chi2.sf(diff.mean() ** 2 / (lrv / len(c)), 1)


def order_statistics(loss, days):
    """How the backtest changes with the loss that is called the worst 1% of 250."""
    simple = {"third worst": worst(loss, 3), "second worst": worst(loss, 2),
              "interpolated": loss.shift(1).rolling(WINDOW).quantile(1 - LEVEL)}
    sigma = volatility(loss)
    scaled = {"third worst": worst(loss / sigma, 3) * sigma, "second worst": worst(loss / sigma, 2) * sigma,
              "interpolated": (loss / sigma).shift(1).rolling(WINDOW).quantile(1 - LEVEL) * sigma}
    # For exchangeable days the next loss is larger than the k-th worst of n with probability k / (n + 1).
    # The interpolated quantile lies between the third and the fourth worst loss.
    design = {"third worst": (3, 3), "second worst": (2, 2), "interpolated": (3, 4)}
    rows = []
    for model, forecasts in [("simple", simple), ("volatility_scaled", scaled)]:
        for rule, forecast in forecasts.items():
            hits = (loss > forecast).reindex(days).to_numpy()
            low, high = (k / (WINDOW + 1) for k in design[rule])
            rows.append(dict(model=model, rule=rule, breaches=int(hits.sum()), breach_rate=hits.mean(),
                             design_rate_low=low, design_rate_high=high, expected_low=low * len(hits),
                             expected_high=high * len(hits), kupiec_p_vs_1pct=kupiec(hits)[1],
                             kupiec_p_vs_design=kupiec(hits, low)[1] if low == high else np.nan,
                             christoffersen_p=christoffersen(hits)[1], rate_after_breach=christoffersen(hits)[2][1]))
    return pd.DataFrame(rows)


def market_state(loss, days):
    """Terciles of the standard deviation of the 20 returns before each day, over the whole test period."""
    before = loss.rolling(STATE_WINDOW).std().shift(1).reindex(days)
    return before, pd.qcut(before, 3, labels=["calm", "middle", "turbulent"])


def equal_rates(k, n):
    """Likelihood-ratio p-value for the same breach rate in every group."""
    k, n = np.asarray(k), np.asarray(n)
    lr = 2 * (sum(loglik(a, b, a / b) for a, b in zip(k, n)) - loglik(k.sum(), n.sum(), k.sum() / n.sum()))
    return chi2.sf(lr, len(k) - 1)


def by_state(d, loss):
    before, state = market_state(loss, d.index)
    after = loss.rolling(STATE_WINDOW).std().shift(1 - STATE_WINDOW).reindex(d.index)
    known = after.notna()
    change = after[known].groupby(state[known], observed=True).mean() / before[known].groupby(state[known], observed=True).mean() - 1
    rows = []
    for model in ["simple", "volatility_scaled"]:
        g = (d.loss > d[model]).groupby(state, observed=True).agg(["sum", "size"])
        p = equal_rates(g["sum"], g["size"])
        for name, r in g.iterrows():
            low, high = beta.ppf([0.025, 0.975], [r["sum"], r["sum"] + 1], [r["size"] - r["sum"] + 1, r["size"] - r["sum"]])
            rows.append(dict(model=model, state=name, days=int(r["size"]), breaches=int(r["sum"]), rate=r["sum"] / r["size"],
                             low=low, high=high, equal_rates_p=p, volatility_change_next_20_days=change[name]))
    return pd.DataFrame(rows)


def score_gain(score_simple, score_scaled):
    """Quantile-loss gain of the scaled forecast, with and without the 2020 crash weeks."""
    crash = (score_simple.index >= CRASH[0]) & (score_simple.index <= CRASH[1])
    rows = []
    for sample, keep in [("all days", np.ones(len(crash), bool)), ("without 20 Feb to 31 Mar 2020", ~crash)]:
        a, b = score_simple[keep], score_scaled[keep]
        rows.append(dict(sample=sample, days=int(keep.sum()), simple_bp=1e4 * a.mean(), scaled_bp=1e4 * b.mean(),
                         reduction=1 - b.mean() / a.mean(), dm_p=dm_test(a - b)))
    table = pd.DataFrame(rows)
    table["share_of_gain_from_crash_weeks"] = (score_simple - score_scaled)[crash].sum() / (score_simple - score_scaled).sum()
    return table


def sensitivity(loss):
    """Other windows and decay values, scored on the days that every setting can forecast."""
    settings = [(250, 3, 0.94), (250, 3, 0.90), (250, 3, 0.97), (500, 5, 0.94)]
    runs = {s: thresholds(loss, rank=s[1], window=s[0], decay=s[2]) for s in settings}
    days = runs[settings[-1]].dropna().index
    _, state = market_state(loss, days)
    rows = []
    for (window, rank, decay), d in runs.items():
        for model in ["simple", "volatility_scaled"]:
            if model == "simple" and decay != DECAY:
                continue
            hits = (d.loss > d[model]).reindex(days)
            by = hits.groupby(state, observed=True).mean()
            rows.append(dict(model=model, window=window, rank=rank, decay=decay if model != "simple" else np.nan,
                             days=len(days), breaches=int(hits.sum()), design_rate=rank / (window + 1),
                             expected=len(days) * rank / (window + 1),
                             kupiec_p_vs_design=kupiec(hits.to_numpy(), rank / (window + 1))[1],
                             equal_rates_p=equal_rates(*hits.groupby(state, observed=True).agg(["sum", "size"]).T.to_numpy()),
                             christoffersen_p=christoffersen(hits.to_numpy())[1],
                             rate_calm=by["calm"], rate_middle=by["middle"], rate_turbulent=by["turbulent"]))
    return pd.DataFrame(rows)


def main():
    loss = -load_prices().pct_change(fill_method=None).dropna()
    d = thresholds(loss).dropna()
    s_simple, simple = evaluate(d, "simple")
    s_scaled, scaled = evaluate(d, "volatility_scaled")
    table = pd.DataFrame([simple, scaled])
    table["dm_p_vs_simple"] = [np.nan, dm_test(s_simple - s_scaled)]
    yearly = pd.DataFrame({m: (d.loss > d[m]).groupby(d.index.year).sum() for m in ["simple", "volatility_scaled"]})
    yearly.insert(0, "days", d.groupby(d.index.year).size())
    results = {"coverage": table, "order_statistics": order_statistics(loss, d.index), "by_state": by_state(d, loss),
               "score_gain": score_gain(pd.Series(s_simple, d.index), pd.Series(s_scaled, d.index)),
               "sensitivity": sensitivity(loss)}
    for name, result in results.items():
        result.to_csv(OUT / f"{name}.csv", index=False)
        print(name, result.round(4).to_string(index=False), sep="\n", end="\n\n")
    yearly.to_csv(OUT / "coverage_by_year.csv", index_label="year")


if __name__ == "__main__":
    main()
