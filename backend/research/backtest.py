"""
Walk-forward backtest: current per-stock model vs pooled models vs baselines.
Run from stocksight/backend:  venv/Scripts/python.exe <this> <prices.pkl>
"""
import pickle
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, ".")
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
warnings.filterwarnings("ignore")

from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from feats import build_panel, feature_cols
from app.services.features import compute_all_features, get_feature_columns

frames = pickle.load(open(sys.argv[1], "rb"))
TEST_START = pd.Timestamp(sys.argv[2] if len(sys.argv) > 2 else "2024-11-11")
STEP = 21
RUN_CURRENT = "--no-current" not in sys.argv

panel = build_panel(frames)
FEATS = feature_cols(panel)
dates = panel.index.unique().sort_values()
test_dates = dates[dates >= TEST_START]
blocks = [test_dates[i:i + STEP] for i in range(0, len(test_dates), STEP)]
print(f"panel rows {len(panel)}, features {len(FEATS)}, test days {len(test_dates)}, blocks {len(blocks)}")

results = []  # rows: method, horizon, date, ticker, pred(return), actual, score(confidence)


def add(method, h, idx, tickers, pred, actual, score=None):
    results.append(pd.DataFrame({
        "method": method, "h": h, "date": idx, "ticker": tickers,
        "pred": np.asarray(pred, float), "actual": np.asarray(actual, float),
        "score": np.asarray(score if score is not None else np.abs(pred), float),
    }))


t0 = time.time()
for bi, block in enumerate(blocks):
    start = block[0]
    test = panel[panel.index.isin(block)]
    for h, ycol in ((1, "y1"), (5, "y5")):
        tst = test.dropna(subset=[ycol])
        if tst.empty:
            continue
        # Embargo: training rows must have their target fully known before the block starts.
        train_end = dates[dates < start][-(h + 1)] if h > 1 else dates[dates < start][-2]
        tr = panel[(panel.index <= train_end)].dropna(subset=[ycol])
        scale = np.sqrt(h)
        ztr = tr[ycol] / (tr["vol20"] * scale)
        ztr = ztr.clip(-5, 5)

        # Baselines
        add("always_up", h, tst.index, tst.ticker, np.ones(len(tst)), tst[ycol])
        mom = tst["r1"] if h == 1 else tst["mom5"]
        add("momentum", h, tst.index, tst.ticker, mom, tst[ycol])
        add("reversal", h, tst.index, tst.ticker, -mom, tst[ycol])

        # Pooled HGB regression on volatility-scaled target
        reg = HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300,
            l2_regularization=1.0, random_state=0)
        reg.fit(tr[FEATS], ztr)
        zp = reg.predict(tst[FEATS])
        add("pooled_hgb_reg", h, tst.index, tst.ticker, zp * tst["vol20"] * scale, tst[ycol], np.abs(zp))

        # Pooled HGB classifier on direction
        clf = HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300,
            l2_regularization=1.0, random_state=0)
        clf.fit(tr[FEATS], (tr[ycol] > 0).astype(int))
        p = clf.predict_proba(tst[FEATS])[:, 1]
        add("pooled_hgb_clf", h, tst.index, tst.ticker, p - 0.5, tst[ycol], np.abs(p - 0.5))

        # Pooled ridge on scaled target
        sc = StandardScaler().fit(tr[FEATS])
        rd = Ridge(alpha=10.0).fit(sc.transform(tr[FEATS]), ztr)
        zr = rd.predict(sc.transform(tst[FEATS]))
        add("pooled_ridge", h, tst.index, tst.ticker, zr, tst[ycol], np.abs(zr))

    # Current approach, 1-day: per ticker RF on the last 2 years, trained on first 80%.
    if RUN_CURRENT:
        for t, df in frames.items():
            if t.startswith("^"):
                continue
            full = compute_all_features(df)
            cols = get_feature_columns()
            full = full.assign(y=full["Close"].pct_change().shift(-1))
            hist = full[full.index < start]
            hist = hist[hist.index >= start - pd.DateOffset(years=2)].iloc[50:-1]  # 2y window, minus warm-up
            n = int(len(hist) * 0.8)
            Xtr, ytr = hist[cols].iloc[:n], hist["y"].iloc[:n]
            sx = StandardScaler().fit(Xtr)
            sy = StandardScaler().fit(ytr.to_numpy().reshape(-1, 1))
            rf = RandomForestRegressor(n_estimators=150, max_depth=8, min_samples_leaf=5, random_state=42, n_jobs=-1)
            rf.fit(sx.transform(Xtr), sy.transform(ytr.to_numpy().reshape(-1, 1)).ravel())
            tb = full[full.index.isin(block)].dropna(subset=["y"])
            if tb.empty:
                continue
            pr = sy.inverse_transform(rf.predict(sx.transform(tb[cols])).reshape(-1, 1)).ravel()
            add("current_rf", 1, tb.index, [t] * len(tb), pr, tb["y"])
    print(f"block {bi + 1}/{len(blocks)} done  {time.time() - t0:.0f}s", flush=True)

res = pd.concat(results, ignore_index=True)
res.to_pickle(sys.argv[1].replace("prices.pkl", "results.pkl"))


def report(res):
    out = []
    for (m, h), g in res.groupby(["method", "h"]):
        hit = np.sign(g.pred) == np.sign(g.actual)
        row = {"method": m, "h": h, "n": len(g), "acc_all": hit.mean() * 100}
        for q in (0.5, 0.25, 0.1):
            thr = g.score.quantile(1 - q)
            sel = g.score >= thr
            row[f"acc_top{int(q * 100)}"] = hit[sel].mean() * 100
        # accuracy by month to see stability
        monthly = hit.groupby(g.date.dt.to_period("M")).mean()
        row["months_above_50"] = f"{(monthly > 0.5).sum()}/{len(monthly)}"
        out.append(row)
    return pd.DataFrame(out).sort_values(["h", "acc_all"], ascending=[True, False])


pd.set_option("display.width", 200)
print(report(res).round(1).to_string(index=False))
