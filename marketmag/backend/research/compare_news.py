"""
Compare the year simulation with and without news inputs.

Usage (from stocksight/backend):
    venv/Scripts/python.exe research/compare_news.py <out_nonews> <out_news> <report.json>

Both runs are scored with the live track record's own code (daily_predictions._stats)
on exactly the same (stock, day) forecasts. The second-half window was fixed before
any results were seen, so it can't be picked to flatter either version.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from app.config import DAILY_UNIVERSE  # noqa: E402
from app.services import news_service  # noqa: E402
from app.services.daily_predictions import _stats  # noqa: E402
from app.services.news_features import build_news_features  # noqa: E402


def load(out_dir):
    f = pd.concat([pd.read_pickle(p) for p in sorted(Path(out_dir).glob("forecasts_*.pkl"))], ignore_index=True)
    return f.sort_values(["as_of_date", "ticker"]).reset_index(drop=True)


def stats(f):
    return _stats(f.replace({np.nan: None}).to_dict("records"))


base, news = load(sys.argv[1]), load(sys.argv[2])
key = ["ticker", "as_of_date"]
common = base[key].merge(news[key], on=key)
base, news = base.merge(common, on=key), news.merge(common, on=key)
days = sorted(common["as_of_date"].unique())
mid = days[len(days) // 2]

# How much of the period actually had news inputs
stored = news_service.load_daily(DAILY_UNIVERSE)
sessions = pd.to_datetime(days)
coverage = {}
for t in DAILY_UNIVERSE:
    feats = build_news_features(stored.get(t), sessions)
    coverage[t] = {
        "known": round(float(feats["news_missing"].notna().mean() * 100), 1),
        "with_articles": round(float((feats["news_count_1d"] > 0).mean() * 100), 1),
        "avg_articles": round(float(feats["news_count_1d"].mean()), 1) if feats["news_count_1d"].notna().any() else None,
    }

report = {
    "period": {"start": days[0], "end": days[-1], "days": len(days), "forecasts": int(len(common)), "second_half_from": mid},
    "full": {"without_news": stats(base), "with_news": stats(news)},
    "second_half": {"without_news": stats(base[base.as_of_date >= mid]), "with_news": stats(news[news.as_of_date >= mid])},
    "agreement_1d": round(float(((base.prob_up_1d >= 0.5) == (news.prob_up_1d >= 0.5)).mean() * 100), 1),
    "prob_change_1d_mean_abs": round(float((base.prob_up_1d - news.prob_up_1d).abs().mean() * 100), 3),
    "news_coverage": coverage,
}
Path(sys.argv[3]).write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")

rows = []
for window in ("full", "second_half"):
    for version in ("without_news", "with_news"):
        s = report[window][version]
        rows.append({"window": window, "version": version, "hit_1d": s["hit_rate_1d"], "always_up_1d": s["always_up_1d"],
                     "hit_5d": s["hit_rate_5d"], "always_up_5d": s["always_up_5d"], "in_range": s["within_band_5d"],
                     "bullish_calls": s["signal_calls_5d"], "bullish_right": s["signal_hit_rate_5d"]})
print(json.dumps(report["period"], default=str))
print(pd.DataFrame(rows).to_string(index=False))
print("same up/down call on", report["agreement_1d"], "% of forecasts; mean |change| in chance-up",
      report["prob_change_1d_mean_abs"], "points")
cov = pd.DataFrame(coverage).T
print("news known on", cov.known.mean().round(1), "% of stock-days; with articles", cov.with_articles.mean().round(1), "%")
