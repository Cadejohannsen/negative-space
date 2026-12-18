"""
Model training, evaluation and multi-day forecasting.

The models predict the next-day *return* rather than the raw price, because returns are
closer to stationary and comparable across stocks. Multi-day forecasts are produced
recursively: each predicted close is appended to the history, indicators are recomputed,
and the next day is predicted from the updated features.
"""
import logging
import threading
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler

from app.config import AVAILABLE_MODELS, get_settings
from app.services.features import build_dataset, prepare_features_for_modeling  # noqa: F401
from app.services.market_hours import next_trading_days

logger = logging.getLogger(__name__)
settings = get_settings()

CONFIDENCE_LEVEL = 0.90
Z_SCORE = 1.645  # two-sided 90% normal interval


class EnsembleRegressor:
    """Average of Ridge, Random Forest and Gradient Boosting."""

    def __init__(self):
        self.models = [get_model(n) for n in ("ridge", "random_forest", "gradient_boosting")]

    def fit(self, X, y):
        for m in self.models:
            m.fit(X, y)
        return self

    def predict(self, X):
        return np.mean([m.predict(X) for m in self.models], axis=0)


def get_model(model_name: str):
    if model_name == "ridge":
        return Ridge(alpha=1.0, random_state=42)
    if model_name == "random_forest":
        return RandomForestRegressor(n_estimators=150, max_depth=8, min_samples_leaf=5, random_state=42, n_jobs=-1)
    if model_name == "gradient_boosting":
        return GradientBoostingRegressor(n_estimators=150, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=42)
    if model_name == "ensemble":
        return EnsembleRegressor()
    raise ValueError(f"Unknown model: {model_name}. Available: {AVAILABLE_MODELS}")


class ModelCache:
    """Trained models keyed by ticker, model and the date of the newest bar used."""

    def __init__(self, max_entries: int = 200):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self.max_entries = max_entries

    def get(self, key: str):
        with self._lock:
            return self._cache.get(key)

    def set(self, key: str, value: Dict[str, Any]) -> None:
        with self._lock:
            if len(self._cache) >= self.max_entries:
                self._cache.pop(next(iter(self._cache)))
            self._cache[key] = value

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()


model_cache = ModelCache()


# ------------------------------------------------------------------ metrics
def calculate_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    mask = y_true != 0
    if not np.any(mask):
        return float("inf")
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def calculate_directional_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    if len(y_true) == 0:
        return 0.0
    return float((np.sign(y_true) == np.sign(y_pred)).mean() * 100)


def _metrics(y_true: pd.Series, y_pred: np.ndarray, close: pd.Series) -> Dict[str, float]:
    """Return-space MAE/RMSE, plus price-space MAPE for next-day close."""
    y_true_arr = y_true.to_numpy(float)
    actual_price = close.to_numpy(float) * (1 + y_true_arr)
    predicted_price = close.to_numpy(float) * (1 + np.asarray(y_pred, float))
    return {
        "mae": float(mean_absolute_error(y_true_arr, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true_arr, y_pred))),
        "mape": calculate_mape(actual_price, predicted_price),
        "directional_accuracy": calculate_directional_accuracy(y_true_arr, y_pred),
    }


def time_based_split(X: pd.DataFrame, y: pd.Series, test_size: float = 0.2) -> Tuple:
    """Chronological split: the newest `test_size` fraction is held out, no shuffling."""
    split_idx = int(len(X) * (1 - test_size))
    return X.iloc[:split_idx], X.iloc[split_idx:], y.iloc[:split_idx], y.iloc[split_idx:]


def calculate_naive_baseline(y_test: pd.Series, today_returns: pd.Series, close: pd.Series) -> Dict[str, float]:
    """Momentum baseline: tomorrow's return will repeat today's return."""
    return _metrics(y_test, today_returns.to_numpy(float), close)


# ------------------------------------------------------------------ training
def train_model(ticker: str, model_name: str, data: pd.DataFrame) -> Dict[str, Any]:
    """Train (or reuse) a model for this ticker and history. Returns model bundle with metrics."""
    if model_name not in AVAILABLE_MODELS:
        raise ValueError(f"Unknown model: {model_name}. Available: {AVAILABLE_MODELS}")

    last_bar = pd.Timestamp(data.index[-1]).isoformat()
    cache_key = f"{ticker}_{model_name}_{len(data)}_{last_bar}_{float(data['Close'].iloc[-1]):.4f}"
    cached = model_cache.get(cache_key)
    if cached is not None:
        logger.info("Using cached model %s", cache_key)
        return cached

    ds = build_dataset(data)
    X, y, close = ds["X"], ds["y"], ds["close"]
    if len(X) < 60:
        raise ValueError(f"Not enough usable history to train a model for {ticker} ({len(X)} rows).")

    X_train, X_test, y_train, y_test = time_based_split(X, y)
    close_test = close.loc[X_test.index]

    # Scalers are fit on training rows only, so no information leaks from the test period.
    scaler = StandardScaler().fit(X_train)
    scaler_y = StandardScaler().fit(y_train.to_numpy().reshape(-1, 1))

    model = get_model(model_name)
    model.fit(scaler.transform(X_train), scaler_y.transform(y_train.to_numpy().reshape(-1, 1)).ravel())

    y_pred = scaler_y.inverse_transform(model.predict(scaler.transform(X_test)).reshape(-1, 1)).ravel()
    metrics = _metrics(y_test, y_pred, close_test)
    baseline = calculate_naive_baseline(y_test, X_test["return"], close_test)
    residual_std = float(np.std(y_test.to_numpy() - y_pred, ddof=1))

    bundle = {
        "model": model,
        "scaler": scaler,
        "scaler_y": scaler_y,
        "metrics": metrics,
        "baseline_metrics": baseline,
        "residual_std": residual_std,
        "train_samples": len(X_train),
        "total_samples": len(X),
    }
    model_cache.set(cache_key, bundle)
    logger.info(
        "Trained %s for %s on %d rows: MAE=%.4f DirAcc=%.1f%%",
        model_name, ticker, len(X_train), metrics["mae"], metrics["directional_accuracy"],
    )
    return bundle


def _predict_return(bundle: Dict[str, Any], features: pd.DataFrame) -> float:
    scaled = bundle["scaler"].transform(features)
    pred_scaled = bundle["model"].predict(scaled)
    return float(bundle["scaler_y"].inverse_transform(np.asarray(pred_scaled).reshape(-1, 1))[0][0])


def generate_predictions(bundle: Dict[str, Any], data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """
    Recursive multi-day forecast with a widening confidence band.

    Band: predicted_price * exp(+/- z * residual_std * sqrt(day)), where residual_std is the
    standard deviation of the model's next-day errors on the held-out test period.
    """
    history = data[["Open", "High", "Low", "Close", "Volume"]].copy()
    last_volume = float(history["Volume"].tail(20).mean())
    sigma = bundle["residual_std"]
    future_dates = next_trading_days(pd.Timestamp(history.index[-1]).date(), horizon)

    rows = []
    for day, future_date in enumerate(future_dates, start=1):
        latest = build_dataset(history)["X_latest"]
        # Cap each step at +/- 2 typical errors so recursive forecasts cannot run away.
        ret = float(np.clip(_predict_return(bundle, latest), -2 * sigma, 2 * sigma))
        prev_close = float(history["Close"].iloc[-1])
        price = prev_close * (1 + ret)
        width = Z_SCORE * sigma * np.sqrt(day)
        rows.append({
            "day": day,
            "date": future_date.isoformat(),
            "predicted_price": price,
            "lower_bound": price * float(np.exp(-width)),
            "upper_bound": price * float(np.exp(width)),
        })
        stamp = pd.Timestamp(future_date)
        if history.index.tz is not None:
            stamp = stamp.tz_localize(history.index.tz)
        history.loc[stamp] = [prev_close, max(prev_close, price), min(prev_close, price), price, last_volume]

    return pd.DataFrame(rows)


def classify_signal(expected_return: float, sigma: float, horizon: int) -> str:
    """Bullish/Bearish only when the expected move is meaningful relative to the noise."""
    threshold = 0.25 * sigma * np.sqrt(horizon)
    if expected_return > threshold:
        return "Bullish"
    if expected_return < -threshold:
        return "Bearish"
    return "Neutral"


def predict(ticker: str, model_name: str, horizon: int, data: pd.DataFrame) -> Dict[str, Any]:
    bundle = train_model(ticker, model_name, data)
    predictions = generate_predictions(bundle, data, horizon)

    last_close = float(data["Close"].iloc[-1])
    final_price = float(predictions["predicted_price"].iloc[-1])
    expected_return = final_price / last_close - 1

    m, b = bundle["metrics"], bundle["baseline_metrics"]
    beats_baseline = m["mae"] < b["mae"] and m["directional_accuracy"] >= b["directional_accuracy"]

    return {
        "ticker": ticker,
        "model": model_name,
        "horizon": horizon,
        "training_date_range": f"{pd.Timestamp(data.index[0]):%Y-%m-%d} to {pd.Timestamp(data.index[-1]):%Y-%m-%d}",
        "training_samples": bundle["train_samples"],
        "last_close": last_close,
        "last_date": f"{pd.Timestamp(data.index[-1]):%Y-%m-%d}",
        "expected_return": expected_return,
        "signal": classify_signal(expected_return, bundle["residual_std"], horizon),
        "confidence_level": CONFIDENCE_LEVEL,
        "historical_data": data.tail(250),
        "predictions": predictions,
        "metrics": m,
        "baseline_metrics": b,
        "beats_baseline": beats_baseline,
        "residual_std": bundle["residual_std"],
    }
