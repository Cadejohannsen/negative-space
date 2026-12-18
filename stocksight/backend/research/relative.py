import pickle, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1]); warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingClassifier
from feats import build_panel, feature_cols
S = sys.argv[1]
prices = pickle.load(open(f"{S}/prices.pkl", "rb"))
panel = build_panel(prices)
FEATS = [c for c in feature_cols(panel) if c != "dow"]
g = prices["^GSPC"]["Close"]
m1, m5 = (g.shift(-1) / g - 1), (g.shift(-5) / g - 1)
panel["rel1"] = panel["y1"] - m1.reindex(panel.index).values
panel["rel5"] = panel["y5"] - m5.reindex(panel.index).values
dates = panel.index.unique().sort_values()
test_dates = dates[dates >= pd.Timestamp("2024-11-11")]
blocks = [test_dates[i:i + 63] for i in range(0, len(test_dates), 63)]
out = []
for block in blocks:
    test = panel[panel.index.isin(block)]
    for h, y in ((1, "rel1"), (5, "rel5")):
        tst = test.dropna(subset=[y]); cut = dates[dates < block[0]][-(h + 1)]
        tr = panel[panel.index <= cut].dropna(subset=[y])
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300,
                                           l2_regularization=1.0, random_state=0).fit(tr[FEATS], (tr[y] > 0).astype(int))
        p = m.predict_proba(tst[FEATS])[:, 1]
        out.append(pd.DataFrame({"h": h, "date": tst.index, "p": p, "a": tst[y].values}))
r = pd.concat(out)
for h, g2 in r.groupby("h"):
    hit = (g2.p >= 0.5) == (g2.a > 0)
    conf = (g2.p - 0.5).abs() >= (g2.p - 0.5).abs().quantile(0.75)
    mon = hit.groupby(g2.date.dt.to_period("M")).mean()
    # rank test: each day, do the model's top-5 stocks beat its bottom-5?
    def spread(d):
        d = d.sort_values("p"); return d.a.tail(5).mean() - d.a.head(5).mean()
    sp = g2.groupby("date").apply(spread)
    print(f"h={h} beat-market acc={hit.mean()*100:.1f}%  base(beat)={(g2.a>0).mean()*100:.1f}%  "
          f"confident25={hit[conf].mean()*100:.1f}%  months>50={(mon>0.5).sum()}/{len(mon)}  "
          f"top5-bottom5 avg={sp.mean()*100:.3f}%  days positive={(sp>0).mean()*100:.1f}%")
