"""Is the 99% loss threshold right? Coverage tests, and a threshold that reacts to volatility."""
import json

import matplotlib
import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import chi2

from risk import OUT, WINDOW, load_prices

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

LEVEL = 0.01
DECAY = 0.94  # RiskMetrics daily value, fixed in advance rather than tuned here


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


def thresholds(loss):
    """Both forecasts for day t use losses up to day t - 1 only."""
    simple = loss.shift(1).rolling(WINDOW).quantile(1 - LEVEL, interpolation="higher")
    # Volatility for day t from squared returns before t, started on the first 60 days.
    r2 = loss.to_numpy() ** 2
    var = np.full(len(r2), np.nan)
    var[60] = np.nanmean(r2[:60])
    for t in range(61, len(r2)):
        var[t] = DECAY * var[t - 1] + (1 - DECAY) * r2[t - 1]
    sigma = pd.Series(np.sqrt(var), loss.index)
    scaled = (loss / sigma).shift(1).rolling(WINDOW).quantile(1 - LEVEL, interpolation="higher") * sigma
    return pd.DataFrame({"loss": loss, "simple": simple, "volatility_scaled": scaled})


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


def main():
    loss = -load_prices().pct_change(fill_method=None).dropna()
    d = thresholds(loss).dropna()
    s_simple, simple = evaluate(d, "simple")
    s_scaled, scaled = evaluate(d, "volatility_scaled")
    table = pd.DataFrame([simple, scaled])
    # Diebold-Mariano test on the daily difference in quantile loss, HAC with 10 lags.
    diff = np.asarray(s_simple - s_scaled)
    c = diff - diff.mean()
    lrv = c @ c / len(c) + 2 * sum((1 - k / 11) * (c[k:] @ c[:-k]) / len(c) for k in range(1, 11))
    stat = diff.mean() / np.sqrt(lrv / len(c))
    table["dm_p_vs_simple"] = [np.nan, chi2.sf(stat**2, 1)]
    table.to_csv(OUT / "coverage.csv", index=False)
    yearly = pd.DataFrame({m: (d.loss > d[m]).groupby(d.index.year).sum() for m in ["simple", "volatility_scaled"]})
    yearly.insert(0, "days", d.groupby(d.index.year).size())
    yearly.to_csv(OUT / "coverage_by_year.csv", index_label="year")
    fig, ax = plt.subplots(figsize=(11, 4.2), layout="constrained")
    x = np.arange(len(yearly))
    ax.bar(x - .2, yearly.simple, .4, label="Simple 250-day threshold", color="#B4532A")
    ax.bar(x + .2, yearly.volatility_scaled, .4, label="Volatility-scaled threshold", color="#006C70")
    ax.plot(x, LEVEL * yearly.days, "k_", ms=24, label="Expected at 1%")
    ax.set(xticks=x, xticklabels=yearly.index, ylabel="Days per year", title="Days with a loss beyond the 99% threshold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(OUT / "coverage.png", dpi=150)
    print(table.T.to_string(), yearly, sep="\n\n")
    return json.loads(table.to_json(orient="records"))


if __name__ == "__main__":
    main()
