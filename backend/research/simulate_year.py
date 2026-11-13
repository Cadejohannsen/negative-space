"""
One-year replay of the daily AI run.

For each trading day in the last year, this does exactly what the app does after
the close: keep only data up to that day (10 years of it), retrain the pooled model
from scratch with the app's own code, and store the 1- and 5-day forecasts. Each
forecast is then scored against the closes that really followed.

Usage (from stocksight/backend):
    venv/Scripts/python.exe research/simulate_year.py <prices.pkl> <out_dir> <chunk> <n_chunks>
Run several chunks at once to use more CPU cores, then research/simulate_report.py.
"""
import logging
import pickle
import sys
import time
import warnings
from pathlib import Path

import pandas as pd

sys.path.insert(0, ".")
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)

from app.config import DAILY_UNIVERSE  # noqa: E402
from app.services import pooled_model  # noqa: E402

prices_path, out_dir, chunk, n_chunks = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
frames = pickle.load(open(prices_path, "rb"))
calendar = frames["SPY"].index
days = list(calendar[-252:])  # one trading year of simulated evenings
mine = days[chunk::n_chunks]

forecasts, daily = [], []
t0 = time.time()
for i, day in enumerate(mine):
    start = day - pd.DateOffset(years=10)
    seen = {t: f[(f.index <= day) & (f.index > start)] for t, f in frames.items()}  # nothing after `day`
    bundle = pooled_model.train(seen, DAILY_UNIVERSE)
    rows = pooled_model.forecast(bundle, seen, DAILY_UNIVERSE)
    for r in rows:
        full = frames[r["ticker"]]["Close"]
        pos = full.index.get_loc(day)
        r["actual_1d"] = float(full.iloc[pos + 1]) if pos + 1 < len(full) else None
        r["actual_5d"] = float(full.iloc[pos + 5]) if pos + 5 < len(full) else None
        r["backtest_dir_accuracy"] = bundle.per_ticker_accuracy.get(r["ticker"])
    forecasts.extend(rows)
    v1, v5 = bundle.horizons[1].validation, bundle.horizons[5].validation
    daily.append({
        "date": day, "val_acc_1d": v1["accuracy"], "val_up_1d": v1["always_up"],
        "val_acc_5d": v5["accuracy"], "val_up_5d": v5["always_up"],
        "range_k_5d": bundle.horizons[5].range_k,
        "cal_slope_1d": float(bundle.horizons[1].calibrator.coef_[0][0]),
        "cal_slope_5d": float(bundle.horizons[5].calibrator.coef_[0][0]),
        "train_rows": sum(len(f) for t, f in seen.items() if t in DAILY_UNIVERSE),
    })
    print(f"chunk {chunk}: {i + 1}/{len(mine)} {day:%Y-%m-%d} {time.time() - t0:.0f}s", flush=True)

out_dir.mkdir(parents=True, exist_ok=True)
pd.DataFrame(forecasts).to_pickle(out_dir / f"forecasts_{chunk}.pkl")
pd.DataFrame(daily).to_pickle(out_dir / f"daily_{chunk}.pkl")
print(f"chunk {chunk} DONE {time.time() - t0:.0f}s", flush=True)
