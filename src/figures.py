"""Draw the README figures and write every README number to outputs/readme_numbers.csv.

Run after risk.py, validation.py and coverage.py, whose tables this script reads.
"""
import matplotlib
import numpy as np
import pandas as pd

from risk import OUT

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#9a9a9a", "#1a1a1a"
STATES = ["calm", "middle", "turbulent"]
plt.rcParams.update({"font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c4c4c4",
                     "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666",
                     "legend.frameon": False, "savefig.dpi": 180, "figure.constrained_layout.use": True})


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def simple_threshold(d):
    fig, ax = plt.subplots(figsize=(8.6, 3.7))
    hits = d[d.loss > d.simple]
    ax.vlines(d.index, 0, 100 * d.loss.clip(lower=0), color="#cccccc", lw=0.7)
    ax.step(d.index, 100 * d.simple, where="post", color=ORANGE, lw=1.8)
    ax.scatter(hits.index, 100 * hits.loss, color=INK, s=16, zorder=3)
    ax.annotate("9.8% for a year", (pd.Timestamp("2020-10-01"), 9.8), (pd.Timestamp("2021-05-01"), 11.6),
                arrowprops={"arrowstyle": "-", "color": GREY}, color=INK)
    ax.set(ylim=(0, 15), ylabel="Loss (%)")
    ax.set_title(f"Daily losses, historical-simulation VaR (line) and its {len(hits)} breaches (dots)")
    save(fig, "simple_threshold")


def three_thresholds(d):
    d = d["2020-01":"2021-06"]
    fig, ax = plt.subplots(figsize=(8.6, 3.7))
    ax.vlines(d.index, 0, 100 * d.loss.clip(lower=0), color="#cccccc", lw=1.4)
    ax.step(d.index, 100 * d.simple, where="post", color=ORANGE, lw=2)
    ax.plot(d.index, 100 * d.volatility_scaled, color=BLUE, lw=2)
    ax.plot(d.index, 100 * d.garch, color=INK, lw=1.6)
    ax.text(pd.Timestamp("2020-10-25"), 10.3, "Historical simulation", color=ORANGE)
    ax.text(pd.Timestamp("2020-04-20"), 17.3, "Volatility-scaled", color=BLUE)
    ax.text(pd.Timestamp("2020-04-01"), 22.3, "GARCH", color=INK)
    ax.set(ylim=(0, 26), ylabel="Loss (%)")
    ax.set_title("99% VaR from January 2020 to June 2021")
    save(fig, "three_thresholds")


def by_state(table, design):
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    x = np.arange(3)
    for shift, model, color, label in [(-0.28, "simple", ORANGE, "Historical simulation"),
                                       (0, "volatility_scaled", BLUE, "Volatility-scaled"),
                                       (0.28, "garch", GREY, "GARCH")]:
        g = table[table.model == model].set_index("state").loc[STATES]
        ax.bar(x + shift, 100 * g.rate, 0.26, color=color, label=label)
        ax.errorbar(x + shift, 100 * g.rate, yerr=100 * np.array([g.rate - g.low, g.high - g.rate]), fmt="none",
                    ecolor=INK, lw=1.1, capsize=3)
        for i, rate in enumerate(g.rate):
            ax.text(i + shift - 0.03, 100 * rate + 0.05, f"{100 * rate:.1f}", ha="right", color=INK, fontsize=10)
    ax.axhline(100 * design, color=INK, ls="--", lw=1.1)
    ax.text(2.45, 100 * design + 0.05, f"{100 * design:.1f}%", ha="left", color=INK)
    ax.set(xticks=x, xticklabels=["Calm", "Middle", "Turbulent"], xlim=(-0.5, 2.7), ylabel="Breaches (% of days)",
           xlabel="Volatility of the 20 days before (terciles)")
    ax.set_title("Breach rate by market state")
    ax.set_ylim(0, 4)
    ax.legend(loc="upper left", ncols=3, fontsize=10)
    save(fig, "by_state")


def numbers(d):
    """One row per README number: what it is, its value, and the table it comes from."""
    read = lambda name: pd.read_csv(OUT / f"{name}.csv")
    rows = []
    def add(source, what, value):
        rows.append((what, value, source))
    add("coverage.py", "first forecast day", str(d.index[0].date()))
    add("coverage.py", "last forecast day", str(d.index[-1].date()))
    c = read("coverage").set_index("model")
    for model, r in c.iterrows():
        for column in ["days", "breaches", "kupiec_p", "kupiec_p_vs_design", "christoffersen_p", "rate_after_breach", "rate_after_quiet_day",
                       "mean_threshold_pct", "quantile_loss_bp"]:
            add("coverage.csv", f"{model}: {column}", r[column])
    for r in read("order_statistics").itertuples():
        for column in ["breaches", "design_rate_low", "design_rate_high", "expected_low", "expected_high",
                       "kupiec_p_vs_1pct", "kupiec_p_vs_design", "christoffersen_p", "rate_after_breach"]:
            add("order_statistics.csv", f"{r.model}, {r.rule}: {column}", getattr(r, column))
    for r in read("by_state").itertuples():
        for column in ["days", "breaches", "rate", "low", "high", "equal_rates_p", "volatility_change_next_20_days"]:
            add("by_state.csv", f"{r.model}, {r.state}: {column}", getattr(r, column))
    for r in read("score_gain").itertuples():
        for column in ["first_bp", "second_bp", "reduction", "dm_p", "share_of_gain_from_crash_weeks"]:
            add("score_gain.csv", f"{r.second} against {r.first}, {r.sample}: {column}", getattr(r, column))
    for r in read("sensitivity").itertuples():
        decay = "" if np.isnan(r.decay) else f", decay {r.decay}"
        for column in ["days", "breaches", "expected", "kupiec_p_vs_design", "equal_rates_p", "christoffersen_p"]:
            add("sensitivity.csv", f"{r.model}, window {r.window}, rank {r.rank}{decay}: {column}", getattr(r, column))
    flat = d.simple[d.simple.round(6) == round(d.simple["2020-06-01"], 6)]
    add("coverage.py", "highest simple VaR (%)", 100 * d.simple.max())
    add("coverage.py", "simple VaR constant from", str(flat.index[0].date()))
    add("coverage.py", "simple VaR constant to", str(flat.index[-1].date()))
    add("coverage.py", "loss on 2020-03-18 (%)", 100 * d.loss["2020-03-18"])
    add("coverage.py", "simple VaR on 2021-03-19 (%)", 100 * d.simple["2021-03-19"])
    add("coverage.py", "simple breaches in 2021", int((d.loss > d.simple)["2021"].sum()))
    add("coverage.py", "highest scaled VaR (%)", 100 * d.volatility_scaled.max())
    add("coverage.py", "day of highest scaled VaR", str(d.volatility_scaled.idxmax().date()))
    add("coverage.py", "highest GARCH VaR (%)", 100 * d.garch.max())
    add("coverage.py", "day of highest GARCH VaR", str(d.garch.idxmax().date()))
    for model in ["volatility_scaled", "garch"]:
        after = d[model]["2020-04-01":]
        add("coverage.py", f"{model}: first day below 6% after March 2020", str(after[after < 0.06].index[0].date()))
    for r in read("funds").itertuples():
        for column in ["breaches", "kupiec_p_vs_design", "christoffersen_p", "rate_after_breach", "quantile_loss_bp",
                       "rate_calm", "rate_turbulent", "equal_rates_p"]:
            add("funds.csv", f"{r.fund}, {r.model}: {column}", getattr(r, column))
    add("coverage.py", "largest loss (%)", 100 * d.loss.max())
    add("coverage.py", "day of largest loss", str(d.loss.idxmax().date()))
    checks = read("daily_alerts").rule.value_counts()
    for rule, count in checks.items():
        add("daily_alerts.csv", f"price check: {rule}", count)
    k = read("coefficients").set_index(["model", "term"])
    add("coefficients.csv", "months in the factor model", k.months.iloc[0])
    for model in ["CAPM", "FF3"]:
        add("coefficients.csv", f"{model} adjusted R2", k.adj_R2[model].iloc[0])
    s = read("stability").set_index(["model", "term"]).loc[("FF3", "SMB")]
    add("stability.csv", "size beta to October 2021", s["fit"])
    add("stability.csv", "size beta from November 2021", s["later"])
    u = read("var_impact").set_index("mode").loc["units"]
    for column in ["clean_mean_pct", "dirty_mean_pct", "clean_breaches", "dirty_breaches"]:
        add("var_impact.csv", f"stress test, cents for dollars: {column}", u[column])
    return pd.DataFrame(rows, columns=["number", "value", "source"])


def main():
    d = pd.read_csv(OUT / "forecasts.csv", index_col="date", parse_dates=True)
    simple_threshold(d)
    three_thresholds(d)
    by_state(pd.read_csv(OUT / "by_state.csv"), 3 / 251)
    table = numbers(d)
    table.to_csv(OUT / "readme_numbers.csv", index=False, float_format="%.10g")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
