"""Round 3: pooled classifier + Platt calibration fitted on an inner validation year. Monthly retrain."""
import pickle, sys, time, warnings
import numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1]); warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from feats import build_panel, feature_cols
S = sys.argv[1]
prices = pickle.load(open(f"{S}/prices.pkl", "rb"))
panel = build_panel(prices)
FEATS = [c for c in feature_cols(panel) if c != "dow"]
dates = panel.index.unique().sort_values()
test_dates = dates[dates >= pd.Timestamp("2024-11-11")]
blocks = [test_dates[i:i + 21] for i in range(0, len(test_dates), 21)]
logit = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
mk = lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300,
                                            l2_regularization=1.0, random_state=0)
out = []; t0 = time.time()
for bi, block in enumerate(blocks):
    test = panel[panel.index.isin(block)]
    for h, y in ((1, "y1"), (5, "y5")):
        tst = test.dropna(subset=[y])
        cut = dates[dates < block[0]][-(h + 1)]
        val_start = dates[dates <= cut][-252]
        inner_cut = dates[dates < val_start][-(h + 1)]
        base = panel[panel.index <= cut].dropna(subset=[y])
        tr_in, val = base[base.index <= inner_cut], base[base.index >= val_start]
        m_in = mk().fit(tr_in[FEATS], (tr_in[y] > 0).astype(int))
        pv = m_in.predict_proba(val[FEATS])[:, 1]
        cal = LogisticRegression(C=1.0).fit(logit(pv).reshape(-1, 1), (val[y] > 0).astype(int))
        pv_cal = cal.predict_proba(logit(pv).reshape(-1, 1))[:, 1]
        c = np.quantile(np.abs(pv_cal - 0.5), 0.75)
        m = mk().fit(base[FEATS], (base[y] > 0).astype(int))
        p = m.predict_proba(tst[FEATS])[:, 1]
        pc = cal.predict_proba(logit(p).reshape(-1, 1))[:, 1]
        out.append(pd.DataFrame({"h": h, "date": tst.index, "ticker": tst.ticker.values, "a": tst[y].values,
                                 "p": p, "pc": pc, "c": c, "slope": cal.coef_[0][0]}))
    print(f"block {bi+1}/{len(blocks)} {time.time()-t0:.0f}s", flush=True)
r = pd.concat(out, ignore_index=True); r.to_pickle(f"{S}/results3.pkl")
for h, g in r.groupby("h"):
    up = g.a > 0
    plain, calb = (g.p >= .5) == up, (g.pc >= .5) == up
    sig = (g.pc - .5).abs() >= g.c
    mon = lambda s: f"{(s.groupby(g.date.dt.to_period('M')).mean() > .5).sum()}/{g.date.dt.to_period('M').nunique()}"
    print(f"h={h} n={len(g)} always_up={up.mean()*100:.1f} plain={plain.mean()*100:.1f} calibrated={calb.mean()*100:.1f} "
          f"(months>50 {mon(calb)})  calls_down={(g.pc<.5).mean()*100:.1f}%  "
          f"signal_share={sig.mean()*100:.1f}% signal_acc={calb[sig].mean()*100:.1f}%  "
          f"bull_acc={calb[sig & (g.pc>=.5)].mean()*100:.1f} n={int((sig&(g.pc>=.5)).sum())}  "
          f"bear_acc={calb[sig & (g.pc<.5)].mean()*100:.1f} n={int((sig&(g.pc<.5)).sum())}  slope={g.slope.mean():.2f}")
