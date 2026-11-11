"""
Round 2: pooled direction classifiers, with/without extra training stocks, with an
"up unless clearly bearish" rule whose margin is picked on an inner validation year,
plus calibrated 5-day ranges. Scored only on the app's 30 stocks.
"""
import pickle
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingClassifier

from feats import build_panel, feature_cols

S = sys.argv[1]
prices = pickle.load(open(f"{S}/prices.pkl", "rb"))
extra = pickle.load(open(f"{S}/extra.pkl", "rb"))
UNIVERSE = [t for t in prices if not t.startswith("^")]
panel = build_panel({**prices, **extra})
FEATS = [c for c in feature_cols(panel) if c != "dow"]
dates = panel.index.unique().sort_values()
test_dates = dates[dates >= pd.Timestamp("2024-11-11")]
STEP = 63  # retrain quarterly (production retrains daily, so this is conservative)
blocks = [test_dates[i:i + STEP] for i in range(0, len(test_dates), STEP)]
DELTAS = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 1.0]  # 1.0 == always up
print(f"rows {len(panel)}  feats {len(FEATS)}  blocks {len(blocks)}", flush=True)


def clf(leaf=300):
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.03, max_leaf_nodes=15,
                                          min_samples_leaf=leaf, l2_regularization=1.0, random_state=0)


def emp_vol(df):
    return np.sqrt((df["vol20"] ** 2 + df["vol60"] ** 2) / 2)


VARIANTS = {
    "clf_30": dict(train_universe="small", leaf=300),
    "clf_105": dict(train_universe="all", leaf=300),
    "clf_105_l1000": dict(train_universe="all", leaf=1000),
}
out = []
t0 = time.time()
for bi, block in enumerate(blocks):
    start = block[0]
    test = panel[panel.index.isin(block) & panel.ticker.isin(UNIVERSE)]
    for h, y in ((1, "y1"), (5, "y5")):
        tst = test.dropna(subset=[y])
        cut = dates[dates < start][-(h + 1)]
        val_start = dates[dates <= cut][-252]
        base = panel[panel.index <= cut].dropna(subset=[y])
        for name, cfg in VARIANTS.items():
            pool = base if cfg["train_universe"] == "all" else base[base.ticker.isin(UNIVERSE)]
            # inner validation: fit on data before the last year, choose the "lean up" margin and range width there
            inner_cut = dates[dates < val_start][-(h + 1)]
            tr_in, val = pool[pool.index <= inner_cut], pool[(pool.index >= val_start) & pool.ticker.isin(UNIVERSE)]
            m_in = clf(cfg["leaf"]).fit(tr_in[FEATS], (tr_in[y] > 0).astype(int))
            pv = m_in.predict_proba(val[FEATS])[:, 1]
            accs = {d: ((np.where(pv >= 0.5 - d, 1, -1) * np.sign(val[y])) > 0).mean() for d in DELTAS}
            best = max(accs, key=accs.get)
            conf_thr = np.quantile(np.abs(pv - 0.5), 0.75)  # top-25% confidence on validation
            sig = emp_vol(val) * np.sqrt(h)
            er_val = (2 * pv - 1) * 0.8 * sig
            k90 = np.quantile(np.abs(np.log1p(val[y]) - np.log1p(er_val)) / sig, 0.90)
            # final fit on everything available
            m = clf(cfg["leaf"]).fit(pool[FEATS], (pool[y] > 0).astype(int))
            p = m.predict_proba(tst[FEATS])[:, 1]
            sig_t = emp_vol(tst) * np.sqrt(h)
            er = (2 * p - 1) * 0.8 * sig_t
            lo, hi = np.log1p(er) - k90 * sig_t, np.log1p(er) + k90 * sig_t
            lr = np.log1p(tst[y])
            out.append(pd.DataFrame({
                "variant": name, "h": h, "date": tst.index, "ticker": tst.ticker.values, "actual": tst[y].values,
                "p": p, "delta": best, "conf_thr": conf_thr,
                "in_band": ((lr >= lo) & (lr <= hi)).values, "k90": k90,
            }))
    print(f"block {bi + 1}/{len(blocks)}  {time.time() - t0:.0f}s", flush=True)

res = pd.concat(out, ignore_index=True)
res.to_pickle(f"{S}/results2.pkl")
rows = []
for (v, h), g in res.groupby(["variant", "h"]):
    up = np.sign(g.actual) > 0
    plain = (g.p >= 0.5) == up
    lean = (g.p >= 0.5 - g.delta) == up
    conf = np.abs(g.p - 0.5) >= g.conf_thr
    rows.append({
        "variant": v, "h": h, "n": len(g), "always_up": up.mean() * 100, "plain": plain.mean() * 100,
        "lean_up": lean.mean() * 100, "deltas": ",".join(f"{d:g}" for d in sorted(g.delta.unique())),
        "conf_share": conf.mean() * 100, "conf_acc": plain[conf].mean() * 100,
        "band90": g.in_band.mean() * 100 if h == 5 else np.nan,
        "months_lean>=up": f"{(lean.groupby(g.date.dt.to_period('M')).mean() >= up.groupby(g.date.dt.to_period('M')).mean()).sum()}/"
                           f"{g.date.dt.to_period('M').nunique()}",
    })
pd.set_option("display.width", 220)
print(pd.DataFrame(rows).round(1).to_string(index=False))
