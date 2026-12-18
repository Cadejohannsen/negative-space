"""Experimental scale-free features for a pooled model (backtest only)."""
import numpy as np
import pandas as pd


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def market_features(gspc: pd.DataFrame, vix: pd.DataFrame) -> pd.DataFrame:
    c = gspc["Close"]
    r = c.pct_change()
    v = vix["Close"].reindex(c.index).ffill()
    m = pd.DataFrame(index=c.index)
    m["mkt_r1"] = r
    m["mkt_r5"] = c.pct_change(5)
    m["mkt_r20"] = c.pct_change(20)
    m["mkt_sma50"] = c / c.rolling(50).mean() - 1
    m["mkt_sma200"] = c / c.rolling(200).mean() - 1
    m["mkt_vol20"] = r.rolling(20).std()
    m["vix"] = v
    m["vix_chg1"] = v.pct_change()
    m["vix_chg5"] = v.pct_change(5)
    m["vix_rel20"] = v / v.rolling(20).mean() - 1
    return m


def stock_features(df: pd.DataFrame, mkt: pd.DataFrame) -> pd.DataFrame:
    c, h, l, o, vol = df["Close"], df["High"], df["Low"], df["Open"], df["Volume"]
    r = c.pct_change()
    f = pd.DataFrame(index=df.index)
    f["r1"] = r
    for k in (1, 2, 3, 4):
        f[f"r1_lag{k}"] = r.shift(k)
    for n in (5, 10, 20, 60, 120):
        f[f"mom{n}"] = c.pct_change(n)
    for n in (10, 20, 50, 200):
        f[f"sma{n}"] = c / c.rolling(n).mean() - 1
    f["rsi14"] = rsi(c, 14)
    f["rsi2"] = rsi(c, 2)
    ema12, ema26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    f["macd_hist"] = (macd - macd.ewm(span=9, adjust=False).mean()) / c
    mid, sd = c.rolling(20).mean(), c.rolling(20).std()
    f["bb_pctb"] = (c - (mid - 2 * sd)) / (4 * sd)
    f["vol10"] = r.rolling(10).std()
    f["vol20"] = r.rolling(20).std()
    f["vol60"] = r.rolling(60).std()
    f["vol_ratio"] = f["vol10"] / f["vol60"]
    f["range"] = (h - l) / c
    f["body"] = (c - o) / o
    f["close_pos"] = (c - l) / (h - l).replace(0, np.nan)
    f["gap"] = o / c.shift(1) - 1
    f["volu_ratio"] = np.log(vol / vol.rolling(20).mean()).replace([np.inf, -np.inf], np.nan)
    f["hi52"] = c / c.rolling(252).max() - 1
    m = mkt.reindex(df.index).ffill()
    f = f.join(m)
    f["rel_r1"] = f["r1"] - f["mkt_r1"]
    f["rel_r5"] = f["mom5"] - f["mkt_r5"]
    f["rel_r20"] = f["mom20"] - f["mkt_r20"]
    cov = r.rolling(60).cov(m["mkt_r1"])
    f["beta60"] = cov / m["mkt_r1"].rolling(60).var()
    f["dow"] = df.index.dayofweek
    # targets (forward-looking, never used as features)
    f["y1"] = c.shift(-1) / c - 1
    f["y5"] = c.shift(-5) / c - 1
    f["close"] = c
    return f


TARGETS = ["y1", "y5", "close"]


def feature_cols(panel):
    return [c for c in panel.columns if c not in TARGETS + ["ticker"]]


def build_panel(frames, market_keys=("^GSPC", "^VIX"), exclude=("^GSPC", "^VIX")):
    mkt = market_features(frames[market_keys[0]], frames[market_keys[1]])
    parts = []
    for t, df in frames.items():
        if t in exclude:
            continue
        f = stock_features(df, mkt)
        f["ticker"] = t
        parts.append(f)
    panel = pd.concat(parts)
    panel.index.name = "date"
    feats = feature_cols(panel)
    panel = panel.replace([np.inf, -np.inf], np.nan).dropna(subset=feats)
    return panel.sort_index(kind="stable")
