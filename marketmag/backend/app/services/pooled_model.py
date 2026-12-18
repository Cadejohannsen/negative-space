"""
The daily forecasting model: one calibrated model for every stock.

What it predicts
    The probability that a stock closes higher 1 and 5 trading days from now.
    From that probability it derives a direction call, a small expected move,
    and a price range that should contain the real close about 90% of the time.

Why it is built this way (full backtest in docs/MODEL_ACCURACY.md)
    * Pooled: one model is trained on all stocks at once (~10 years x 30 stocks,
      ~68,000 rows) instead of one tiny model per stock (~400 rows), which mostly
      memorised noise. Every input is scale-free (returns and ratios, not dollar
      prices) so stocks of any price can share a model.
    * Market context: the S&P 500 and the VIX are inputs, because most of a
      stock's daily move is the whole market moving.
    * Direct horizons: the 5-day forecast has its own model rather than
      predicting one day five times and compounding the errors.
    * Calibrated: a model trained up to a year ago is checked on the most recent
      year, and its probabilities are re-scaled (Platt scaling) so that "60%"
      really means right 60% of the time. The same year sets the width of the
      price range. Nothing from the year being checked leaks into that check.

Honest expectations
    Daily direction is close to random. In a 2-year walk-forward test this model
    scored 51.6% (1 day) and 53.0% (5 days), the same as "always predict up",
    because calibration shows the price/volume signal is weak: the model mostly
    learns that stocks rise slightly more often than they fall. The old per-stock
    random forest scored 49.8% (1 day) on the same test.
"""
import logging
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

from app.services.news_features import NEWS_FEATURES, build_news_features

logger = logging.getLogger(__name__)

MODEL_NAME = "pooled_gbm"
MODEL_NAME_NEWS = "pooled_gbm_news"  # same model plus the four news inputs
MARKET_INDEX = "^GSPC"
VOLATILITY_INDEX = "^VIX"
MARKET_TICKERS = (MARKET_INDEX, VOLATILITY_INDEX)
HORIZONS = (1, 5)
VALIDATION_DAYS = 252  # one trading year, used to calibrate and to report accuracy
SIGNAL_PROBABILITY = 0.55  # Bullish / Bearish only when at least this sure
RANGE_COVERAGE = 0.90
MIN_ROWS = 200  # history a stock needs before it can be forecast


# ------------------------------------------------------------------ features
def _rsi(close: pd.Series, n: int) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / down.replace(0, np.nan))


def market_features(index: pd.DataFrame, vix: pd.DataFrame) -> pd.DataFrame:
    c = index["Close"]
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


def stock_features(df: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    """Scale-free features for one stock, using only data up to each day."""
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
    f["rsi14"] = _rsi(c, 14)
    f["rsi2"] = _rsi(c, 2)
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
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
    f["volu_ratio"] = np.log(vol / vol.rolling(20).mean())
    f["hi52"] = c / c.rolling(252).max() - 1
    f = f.join(market.reindex(df.index).ffill())
    f["rel_r1"] = f["r1"] - f["mkt_r1"]
    f["rel_r5"] = f["mom5"] - f["mkt_r5"]
    f["rel_r20"] = f["mom20"] - f["mkt_r20"]
    f["beta60"] = r.rolling(60).cov(f["mkt_r1"]) / f["mkt_r1"].rolling(60).var()
    return f.replace([np.inf, -np.inf], np.nan)


FEATURES = [
    "r1", "r1_lag1", "r1_lag2", "r1_lag3", "r1_lag4",
    "mom5", "mom10", "mom20", "mom60", "mom120",
    "sma10", "sma20", "sma50", "sma200",
    "rsi14", "rsi2", "macd_hist", "bb_pctb",
    "vol10", "vol20", "vol60", "vol_ratio",
    "range", "body", "close_pos", "gap", "volu_ratio", "hi52",
    "mkt_r1", "mkt_r5", "mkt_r20", "mkt_sma50", "mkt_sma200", "mkt_vol20",
    "vix", "vix_chg1", "vix_chg5", "vix_rel20",
    "rel_r1", "rel_r5", "rel_r20", "beta60",
]


NewsInputs = Optional[Dict[str, pd.DataFrame]]  # ticker -> stored news rows (news_service.load_daily)


def _with_news(f: pd.DataFrame, ticker: str, news: NewsInputs) -> pd.DataFrame:
    """Add the news inputs for one stock. A stock with no stored news gets NaN (unknown)."""
    if news is None:
        return f
    return f.join(build_news_features(news.get(ticker), f.index))


def build_panel(frames: Dict[str, pd.DataFrame], tickers: Iterable[str], news: NewsInputs = None) -> pd.DataFrame:
    """Features for every (day, stock), plus the forward returns used as training targets.
    With `news`, the four news inputs are added (NaN wherever news is unknown)."""
    market = market_features(frames[MARKET_INDEX], frames[VOLATILITY_INDEX])
    parts = []
    for t in tickers:
        df = frames.get(t)
        if df is None or len(df) < MIN_ROWS:
            continue
        f = _with_news(stock_features(df, market), t, news)
        c = df["Close"]
        for hz in HORIZONS:
            f[f"y{hz}"] = c.shift(-hz) / c - 1  # target only, never an input
        f["close"] = c
        f["ticker"] = t
        parts.append(f)
    if not parts:
        raise ValueError("No stock had enough history to build the model")
    panel = pd.concat(parts)
    panel.index.name = "date"
    return panel.sort_index(kind="stable")


def _scale(rows: pd.DataFrame, horizon: int) -> np.ndarray:
    """Typical size of a move over `horizon` days, from recent and longer-run volatility."""
    return np.sqrt((rows["vol20"] ** 2 + rows["vol60"] ** 2) / 2).to_numpy() * np.sqrt(horizon)


def _classifier() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300,
        l2_regularization=1.0, random_state=0,
    )


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p)).reshape(-1, 1)


def expected_return(prob_up: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """(chance up - chance down) x the average size of a move (~0.8 standard deviations)."""
    return (2 * prob_up - 1) * 0.8 * scale


# ------------------------------------------------------------------ training
@dataclass
class HorizonModel:
    horizon: int
    model: HistGradientBoostingClassifier
    calibrator: LogisticRegression
    range_k: float  # half-width of the ~90% range, in units of _scale()
    validation: dict = field(default_factory=dict)
    features: List[str] = field(default_factory=lambda: list(FEATURES))

    def prob_up(self, rows: pd.DataFrame) -> np.ndarray:
        raw = self.model.predict_proba(rows[self.features])[:, 1]
        return self.calibrator.predict_proba(_logit(raw))[:, 1]


@dataclass
class PooledBundle:
    as_of: str
    trained_on: List[str]
    horizons: Dict[int, HorizonModel]
    per_ticker_accuracy: Dict[str, float]  # 1-day, validation year
    per_ticker_baseline: Dict[str, float]  # "always up" over the same days
    uses_news: bool = False


def _train_horizon(panel: pd.DataFrame, horizon: int, features: List[str] = FEATURES) -> HorizonModel:
    """News inputs may be NaN (unknown); the classifier handles that, so only the
    price inputs and the target decide which rows are usable."""
    y = f"y{horizon}"
    rows = panel.dropna(subset=FEATURES + [y])
    dates = rows.index.unique().sort_values()
    if len(dates) < VALIDATION_DAYS * 2:
        raise ValueError("Not enough history to train and validate the model")

    # 1) Validation: train on everything up to a year ago (with a gap of `horizon`
    #    days so no training target overlaps the year), then check on that year.
    val_start = dates[-VALIDATION_DAYS]
    inner_end = dates[dates < val_start][-(horizon + 1)]
    train_in, val = rows[rows.index <= inner_end], rows[rows.index >= val_start]
    inner = _classifier().fit(train_in[features], (train_in[y] > 0).astype(int))
    raw_val = inner.predict_proba(val[features])[:, 1]
    up_val = (val[y] > 0).astype(int).to_numpy()
    calibrator = LogisticRegression(C=1.0).fit(_logit(raw_val), up_val)
    p_val = calibrator.predict_proba(_logit(raw_val))[:, 1]

    scale_val = _scale(val, horizon)
    centre = np.log1p(expected_return(p_val, scale_val))
    misses = np.abs(np.log1p(val[y].to_numpy()) - centre) / scale_val
    range_k = float(np.quantile(misses, RANGE_COVERAGE))

    hit = (p_val >= 0.5) == (up_val == 1)
    validation = {
        "start": f"{val_start:%Y-%m-%d}",
        "end": f"{val.index.max():%Y-%m-%d}",
        "forecasts": int(len(val)),
        "accuracy": round(float(hit.mean() * 100), 1),
        "always_up": round(float(up_val.mean() * 100), 1),
        "per_ticker_accuracy": (pd.Series(hit, index=val["ticker"].values).groupby(level=0).mean() * 100).round(1).to_dict(),
        "per_ticker_always_up": (pd.Series(up_val, index=val["ticker"].values).groupby(level=0).mean() * 100).round(1).to_dict(),
    }

    # 2) Final model: same settings, trained on everything whose outcome is known.
    final = _classifier().fit(rows[features], (rows[y] > 0).astype(int))
    logger.info("Pooled %dd model: validation accuracy %.1f%% (always-up %.1f%%), range k=%.2f",
                horizon, validation["accuracy"], validation["always_up"], range_k)
    return HorizonModel(horizon, final, calibrator, range_k, validation, list(features))


def train(frames: Dict[str, pd.DataFrame], train_tickers: Iterable[str], news: NewsInputs = None) -> PooledBundle:
    """Pass `news` (from news_service.load_daily) to train with the news inputs."""
    tickers = [t for t in train_tickers if t not in MARKET_TICKERS]
    panel = build_panel(frames, tickers, news)
    features = FEATURES + NEWS_FEATURES if news is not None else FEATURES
    horizons = {h: _train_horizon(panel, h, features) for h in HORIZONS}
    v1 = horizons[1].validation
    return PooledBundle(
        as_of=f"{panel.index.max():%Y-%m-%d}",
        trained_on=sorted(panel["ticker"].unique()),
        horizons=horizons,
        per_ticker_accuracy=v1["per_ticker_accuracy"],
        per_ticker_baseline=v1["per_ticker_always_up"],
        uses_news=news is not None,
    )


# ------------------------------------------------------------------ forecasting
def classify_signal(prob_up: float) -> str:
    if prob_up >= SIGNAL_PROBABILITY:
        return "Bullish"
    if prob_up <= 1 - SIGNAL_PROBABILITY:
        return "Bearish"
    return "Neutral"


def forecast(bundle: PooledBundle, frames: Dict[str, pd.DataFrame], tickers: Iterable[str],
             news: NewsInputs = None) -> List[dict]:
    """1- and 5-day forecasts from each stock's most recent completed day.
    A bundle trained with news needs the same `news` here."""
    if bundle.uses_news and news is None:
        raise ValueError("This model was trained with news inputs; pass news to forecast()")
    market = market_features(frames[MARKET_INDEX], frames[VOLATILITY_INDEX])
    out = []
    for t in tickers:
        df = frames.get(t)
        if df is None or len(df) < MIN_ROWS or t in MARKET_TICKERS:
            continue
        latest = _with_news(stock_features(df, market), t, news if bundle.uses_news else None).iloc[[-1]]
        if latest[["vol20", "vol60"]].isna().any(axis=None):
            continue
        last_close = float(df["Close"].iloc[-1])
        row: Dict[str, Optional[float] | str] = {"ticker": t, "as_of_date": f"{df.index[-1]:%Y-%m-%d}",
                                                 "last_close": last_close}
        for h, hm in bundle.horizons.items():
            p = float(hm.prob_up(latest)[0])
            scale = float(_scale(latest, h)[0])
            er = float(expected_return(np.array([p]), np.array([scale]))[0])
            row[f"prob_up_{h}d"] = p
            row[f"expected_return_{h}d"] = er
            row[f"pred_{h}d"] = last_close * (1 + er)
            if h == 5:
                centre = np.log1p(er)
                row["lower_5d"] = last_close * float(np.exp(centre - hm.range_k * scale))
                row["upper_5d"] = last_close * float(np.exp(centre + hm.range_k * scale))
        row["signal"] = classify_signal(row["prob_up_5d"])
        out.append(row)
    return out


def report(bundle: PooledBundle) -> dict:
    """Summary of the validation year, for the API and the accuracy log."""
    return {
        "model": MODEL_NAME_NEWS if bundle.uses_news else MODEL_NAME,
        "as_of": bundle.as_of,
        "trained_on": len(bundle.trained_on),
        "horizons": {
            f"{h}d": {k: v for k, v in hm.validation.items() if not k.startswith("per_ticker")}
            | {"range_k": round(hm.range_k, 3)}
            for h, hm in bundle.horizons.items()
        },
    }
