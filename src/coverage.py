"""Backtest of one-day 99% Value at Risk: historical simulation, a volatility-scaled version and a GARCH version.

Writes coverage tests, the effect of the order statistic, results by market state, a sensitivity table and the same
backtest on three other funds.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter
from scipy.special import xlogy
from scipy.stats import beta, chi2

from risk import OUT, WINDOW, load_prices

LEVEL = 0.01
DECAY = 0.94  # RiskMetrics daily value, fixed in advance rather than tuned here
STATE_WINDOW = 20
# The six weeks around the March 2020 crash, left out in one comparison.
CRASH = ("2020-02-20", "2020-03-31")
MODELS = ["simple", "volatility_scaled", "garch"]
FUNDS = {"S Fund": "small and mid-size US stocks", "C Fund": "large US stocks", "I Fund": "international stocks", "F Fund": "US bonds"}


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


def garch_path(r2, omega, alpha, beta, start):
    """Variance for every day in ``r2`` and for the day after. The variance of day t uses squared returns before t."""
    return lfilter([1], [1, -beta], np.r_[start, omega + alpha * r2])


def fit_garch(r2):
    """Normal likelihood estimate of GARCH(1,1) with the long-run variance set to the sample variance."""
    long_run = r2.mean()
    y = r2 / long_run

    def loss(p):
        alpha, beta = p
        if alpha < 0 or beta < 0 or alpha + beta > 0.9999:
            return 1e10
        var = garch_path(y, 1 - alpha - beta, alpha, beta, 1.0)[:-1]
        return np.sum(np.log(var) + y / var)

    best = min((minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-4})
                for start in [(0.10, 0.85), (0.15, 0.70)]), key=lambda m: m.fun)
    alpha, beta = best.x
    return (1 - alpha - beta) * long_run, alpha, beta, long_run


def garch_threshold(loss, days, rank=3, window=WINDOW):
    """Third-largest of the last 250 losses, each divided by its GARCH volatility, times the forecast for the day.

    The model is refitted at the first forecast of every month on all earlier days since 2010.
    """
    x = loss.to_numpy()
    forecast = pd.Series(np.nan, days)
    fits, month = [], None
    for day, t in zip(days, loss.index.get_indexer(days)):
        if (day.year, day.month) != month:
            month = (day.year, day.month)
            parameters = fit_garch(x[:t] ** 2)
            fits.append((day, *parameters))
        sigma = np.sqrt(garch_path(x[:t] ** 2, *parameters))
        scaled = x[t - window:t] / sigma[t - window:t]
        forecast[day] = np.partition(scaled, -rank)[-rank] * sigma[t]
    return forecast, pd.DataFrame(fits, columns=["first_day", "omega", "alpha", "beta", "long_run_variance"])


def all_thresholds(loss):
    """The three forecasts on the days that all of them cover, and the GARCH estimates."""
    d = thresholds(loss).dropna()
    d["garch"], fits = garch_threshold(loss, d.index)
    return d, fits


def evaluate(d, model):
    hits = (d.loss > d[model]).to_numpy()
    uc, p_uc = kupiec(hits)
    ind, p_ind, after = christoffersen(hits)
    # Quantile loss: lower is better, rewards thresholds that are tight and rarely passed.
    score = np.where(hits, 1 - LEVEL, -LEVEL) * (d.loss - d[model])
    return score, dict(
        model=model, days=len(d), breaches=int(hits.sum()), expected=LEVEL * len(d), breach_rate=hits.mean(),
        kupiec_p=p_uc, kupiec_p_vs_design=kupiec(hits, 3 / (WINDOW + 1))[1], christoffersen_p=p_ind, joint_p=chi2.sf(uc + ind, 2), rate_after_quiet_day=after[0],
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
    for model in MODELS:
        g = (d.loss > d[model]).groupby(state, observed=True).agg(["sum", "size"])
        p = equal_rates(g["sum"], g["size"])
        for name, r in g.iterrows():
            low, high = beta.ppf([0.025, 0.975], [r["sum"], r["sum"] + 1], [r["size"] - r["sum"] + 1, r["size"] - r["sum"]])
            rows.append(dict(model=model, state=name, days=int(r["size"]), breaches=int(r["sum"]), rate=r["sum"] / r["size"],
                             low=low, high=high, equal_rates_p=p, volatility_change_next_20_days=change[name]))
    return pd.DataFrame(rows)


def score_gain(scores):
    """Difference in quantile loss for every pair of forecasts, with and without the 2020 crash weeks."""
    crash = (scores.index >= CRASH[0]) & (scores.index <= CRASH[1])
    rows = []
    for first, second in [("simple", "volatility_scaled"), ("simple", "garch"), ("volatility_scaled", "garch")]:
        gain = scores[first] - scores[second]
        for sample, keep in [("all days", np.ones(len(crash), bool)), ("without 20 Feb to 31 Mar 2020", ~crash)]:
            a, b = scores[first][keep].mean(), scores[second][keep].mean()
            rows.append(dict(first=first, second=second, sample=sample, days=int(keep.sum()), first_bp=1e4 * a, second_bp=1e4 * b,
                             reduction=1 - b / a, dm_p=dm_test(gain[keep]), share_of_gain_from_crash_weeks=gain[crash].sum() / gain.sum()))
    return pd.DataFrame(rows)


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


def backtest_fund(d, loss):
    """Test results per model with the breach rates by market state, and the daily quantile losses."""
    scores, rows = {}, []
    states = by_state(d, loss)
    for model in MODELS:
        scores[model], row = evaluate(d, model)
        g = states[states.model == model].set_index("state")
        row |= {f"rate_{name}": g.rate[name] for name in g.index} | {"equal_rates_p": g.equal_rates_p.iloc[0]}
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(scores, d.index), states


def main():
    funds = []
    for fund, holds in FUNDS.items():
        loss = -load_prices(fund).pct_change(fill_method=None).dropna()
        d, fits = all_thresholds(loss)
        table, scores, states = backtest_fund(d, loss)
        funds.append(table.assign(fund=fund, holds=holds))
        if fund == "S Fund":
            main_fund = loss, d, fits, table, scores, states
    loss, d, fits, table, scores, states = main_fund
    funds = pd.concat(funds)
    funds = funds[["fund", "holds", *funds.columns.drop(["fund", "holds"])]]
    yearly = pd.DataFrame({m: (d.loss > d[m]).groupby(d.index.year).sum() for m in MODELS})
    yearly.insert(0, "days", d.groupby(d.index.year).size())
    results = {"coverage": table, "order_statistics": order_statistics(loss, d.index), "by_state": states,
               "score_gain": score_gain(scores), "sensitivity": sensitivity(loss), "funds": funds, "garch_fits": fits}
    for name, result in results.items():
        result.to_csv(OUT / f"{name}.csv", index=False, float_format="%.10g")
        print(name, result.round(4).to_string(index=False), sep="\n", end="\n\n")
    d.to_csv(OUT / "forecasts.csv", index_label="date", float_format="%.10g")
    yearly.to_csv(OUT / "coverage_by_year.csv", index_label="year")


if __name__ == "__main__":
    main()
