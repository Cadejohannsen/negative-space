"""
Combine the simulate_year.py chunks into a report.

Usage (from stocksight/backend):
    venv/Scripts/python.exe research/simulate_report.py <out_dir> <report_dir>
Writes simulation.json (for the results page), forecasts.csv and daily.csv.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from app.services.daily_predictions import _stats  # noqa: E402  (same scoring as the live app)

out_dir, report_dir = Path(sys.argv[1]), Path(sys.argv[2])
report_dir.mkdir(parents=True, exist_ok=True)
f = pd.concat([pd.read_pickle(p) for p in sorted(out_dir.glob("forecasts_*.pkl"))], ignore_index=True)
d = pd.concat([pd.read_pickle(p) for p in sorted(out_dir.glob("daily_*.pkl"))], ignore_index=True)
f["as_of_date"] = pd.to_datetime(f["as_of_date"])
f = f.sort_values(["as_of_date", "ticker"]).reset_index(drop=True)
d = d.sort_values("date").reset_index(drop=True)

f["hit_1d"] = np.where(f.actual_1d.notna(), (f.pred_1d - f.last_close) * (f.actual_1d - f.last_close) > 0, np.nan)
f["up_1d"] = np.where(f.actual_1d.notna(), f.actual_1d > f.last_close, np.nan)
f["hit_5d"] = np.where(f.actual_5d.notna(), (f.pred_5d - f.last_close) * (f.actual_5d - f.last_close) > 0, np.nan)
f["up_5d"] = np.where(f.actual_5d.notna(), f.actual_5d > f.last_close, np.nan)
f["in_band"] = np.where(f.actual_5d.notna(), (f.lower_5d <= f.actual_5d) & (f.actual_5d <= f.upper_5d), np.nan)

overall = _stats(f.assign(as_of_date=f.as_of_date.dt.strftime("%Y-%m-%d")).replace({np.nan: None}).to_dict("records"))

# Per day: how the live scoreboard would have looked on that evening (cumulative)
by_day = f.groupby("as_of_date").agg(
    hit_1d=("hit_1d", "mean"), up_1d=("up_1d", "mean"), hit_5d=("hit_5d", "mean"), up_5d=("up_5d", "mean"),
    in_band=("in_band", "mean"), n1=("hit_1d", "count"), n5=("hit_5d", "count"),
    bullish=("signal", lambda s: (s == "Bullish").sum()), bearish=("signal", lambda s: (s == "Bearish").sum()),
    prob_max=("prob_up_5d", "max"), prob_min=("prob_up_5d", "min"), prob_mean=("prob_up_5d", "mean"),
    calls_down_1d=("prob_up_1d", lambda s: (s < 0.5).sum()),
).reset_index()


def cumulative(hit, n):
    total = (hit * n).cumsum()
    count = n.cumsum()
    return (total / count.replace(0, np.nan) * 100).round(2)


by_day["cum_hit_1d"] = cumulative(by_day.hit_1d.fillna(0), by_day.n1)
by_day["cum_up_1d"] = cumulative(by_day.up_1d.fillna(0), by_day.n1)
by_day["cum_hit_5d"] = cumulative(by_day.hit_5d.fillna(0), by_day.n5)
by_day["cum_up_5d"] = cumulative(by_day.up_5d.fillna(0), by_day.n5)
by_day["cum_band"] = cumulative(by_day.in_band.fillna(0), by_day.n5)
by_day = by_day.merge(d.rename(columns={"date": "as_of_date"}), on="as_of_date", how="left")

monthly = f.groupby(f.as_of_date.dt.to_period("M")).agg(
    hit_1d=("hit_1d", "mean"), up_1d=("up_1d", "mean"), hit_5d=("hit_5d", "mean"), up_5d=("up_5d", "mean"),
    in_band=("in_band", "mean"), forecasts=("ticker", "count"),
    signals=("signal", lambda s: int((s != "Neutral").sum())),
).reset_index()
monthly["month"] = monthly.as_of_date.astype(str)
monthly = monthly.drop(columns="as_of_date")
for c in ("hit_1d", "up_1d", "hit_5d", "up_5d", "in_band"):
    monthly[c] = (monthly[c] * 100).round(1)

signals = f[f.signal != "Neutral"]
sig_scored = signals[signals.actual_5d.notna()]
signal_summary = {
    "count": int(len(signals)),
    "bullish": int((signals.signal == "Bullish").sum()),
    "bearish": int((signals.signal == "Bearish").sum()),
    "scored": int(len(sig_scored)),
    "right": round(float(((sig_scored.actual_5d > sig_scored.last_close) == (sig_scored.signal == "Bullish")).mean() * 100), 1)
    if len(sig_scored) else None,
}

per_ticker = f.groupby("ticker").agg(hit_1d=("hit_1d", "mean"), up_1d=("up_1d", "mean"),
                                     hit_5d=("hit_5d", "mean"), in_band=("in_band", "mean")).reset_index()
for c in ("hit_1d", "up_1d", "hit_5d", "in_band"):
    per_ticker[c] = (per_ticker[c] * 100).round(1)

first, last = d.iloc[0], d.iloc[-1]
report = {
    "period": {"start": f"{d.date.min():%Y-%m-%d}", "end": f"{d.date.max():%Y-%m-%d}", "days": int(len(d)),
               "forecasts": int(len(f)), "retrains": int(len(d))},
    "overall": overall,
    "signals": signal_summary,
    "growth": {
        "train_rows_start": int(first.train_rows), "train_rows_end": int(last.train_rows),
        "val_acc_1d_start": float(first.val_acc_1d), "val_acc_1d_end": float(last.val_acc_1d),
        "cal_slope_1d_start": round(float(first.cal_slope_1d), 3), "cal_slope_1d_end": round(float(last.cal_slope_1d), 3),
        "prob_spread_start": round(float(by_day.prob_max.iloc[0] - by_day.prob_min.iloc[0]) * 100, 2),
        "prob_spread_end": round(float(by_day.prob_max.iloc[-1] - by_day.prob_min.iloc[-1]) * 100, 2),
    },
    "monthly": monthly.replace({np.nan: None}).to_dict("records"),
    "daily": [
        {"date": f"{r.as_of_date:%Y-%m-%d}",
         **{k: (None if pd.isna(getattr(r, k)) else round(float(getattr(r, k)), 4)) for k in (
             "cum_hit_1d", "cum_up_1d", "cum_hit_5d", "cum_up_5d", "cum_band", "val_acc_1d", "val_up_1d",
             "val_acc_5d", "val_up_5d", "cal_slope_1d", "cal_slope_5d", "range_k_5d", "prob_max", "prob_min",
             "prob_mean", "bullish", "bearish", "calls_down_1d")}}
        for r in by_day.itertuples()
    ],
    "per_ticker": per_ticker.replace({np.nan: None}).to_dict("records"),
}
(report_dir / "simulation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
f.drop(columns=["hit_1d", "up_1d", "hit_5d", "up_5d", "in_band"]).to_csv(report_dir / "forecasts.csv", index=False)
by_day.to_csv(report_dir / "daily.csv", index=False)
print(json.dumps({k: report[k] for k in ("period", "overall", "signals", "growth")}, indent=1))
print(monthly.to_string(index=False))
