"""Current app model (per-stock RF, recursive 5-day) on every 5th test day. Also records its 5d band coverage."""
import logging
import pickle
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)

from app.services.model_service import generate_predictions, train_model

frames = pickle.load(open(sys.argv[1], "rb"))
TEST_START = pd.Timestamp("2024-11-11")
rows = []
t0 = time.time()
for t, df in frames.items():
    if t.startswith("^"):
        continue
    days = df.index[df.index >= TEST_START][:-5:5]
    bundle, bundle_month = None, None
    for d in days:
        pos = df.index.get_loc(d)
        hist = df.iloc[: pos + 1]
        hist = hist[hist.index >= d - pd.DateOffset(years=2)]  # app trains on 2y of history
        month = (d.year, d.month)
        if month != bundle_month:  # retrain monthly
            bundle, bundle_month = train_model(t, "random_forest", hist), month
        preds = generate_predictions(bundle, hist.tail(300), 5)
        close = float(df["Close"].iloc[pos])
        rows.append({
            "ticker": t, "date": d, "close": close,
            "pred_1d": float(preds.predicted_price.iloc[0]), "pred_5d": float(preds.predicted_price.iloc[-1]),
            "lo": float(preds.lower_bound.iloc[-1]), "hi": float(preds.upper_bound.iloc[-1]),
            "a1": float(df["Close"].iloc[pos + 1]), "a5": float(df["Close"].iloc[pos + 5]),
        })
    print(t, f"{time.time() - t0:.0f}s", flush=True)

r = pd.DataFrame(rows)
r.to_pickle(sys.argv[1].replace("prices.pkl", "current5d.pkl"))
hit1 = ((r.pred_1d - r.close) * (r.a1 - r.close) > 0).mean() * 100
hit5 = ((r.pred_5d - r.close) * (r.a5 - r.close) > 0).mean() * 100
band = ((r.a5 >= r.lo) & (r.a5 <= r.hi)).mean() * 100
print(f"CURRENT  n={len(r)}  1d={hit1:.1f}%  5d={hit5:.1f}%  band90={band:.1f}%  "
      f"always_up_5d={(r.a5 > r.close).mean() * 100:.1f}%")
