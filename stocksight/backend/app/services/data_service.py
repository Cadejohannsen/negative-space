"""Price data from Yahoo Finance (via yfinance) with a small thread-safe TTL cache."""
import logging
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import yfinance as yf

from app.config import get_settings
from app.schemas import TICKER_RE

logger = logging.getLogger(__name__)
settings = get_settings()

INTRADAY_INTERVALS = {"1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h"}
VALID_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}
VALID_INTERVALS = INTRADAY_INTERVALS | {"1d", "5d", "1wk", "1mo", "3mo"}
OHLCV = ["Open", "High", "Low", "Close", "Volume"]


class DataCache:
    """In-memory cache where each entry has its own time-to-live."""

    def __init__(self):
        self._cache: Dict[str, Tuple[Any, float]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            value, expires = entry
            if time.monotonic() >= expires:
                del self._cache[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        ttl = settings.cache_ttl if ttl is None else ttl
        with self._lock:
            self._cache[key] = (value, time.monotonic() + ttl)

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()


cache = DataCache()


def validate_ticker(ticker: str) -> str:
    ticker = (ticker or "").upper().strip()
    if not ticker:
        raise ValueError("Ticker cannot be empty")
    if len(ticker) > 12:
        raise ValueError("Ticker must be 12 characters or less")
    if not TICKER_RE.match(ticker):
        raise ValueError("Ticker must contain only letters, numbers, dots, dashes, = or ^")
    return ticker


def _clean(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep OHLCV columns, drop rows with no close, fill small gaps."""
    frame = frame[[c for c in OHLCV if c in frame.columns]].copy()
    frame = frame.dropna(subset=["Close"])
    frame = frame.ffill().bfill()
    if "Volume" in frame.columns:
        frame["Volume"] = frame["Volume"].fillna(0)
    return frame


def split_download(raw: pd.DataFrame, tickers: List[str]) -> Dict[str, pd.DataFrame]:
    """Turn a yfinance download (single or multi ticker) into one clean frame per ticker."""
    out: Dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        return out
    if isinstance(raw.columns, pd.MultiIndex):
        level0 = set(raw.columns.get_level_values(0))
        for t in tickers:
            if t in level0:
                frame = raw[t]
            elif len(tickers) == 1:
                frame = raw.copy()
                frame.columns = frame.columns.get_level_values(0)
            else:
                continue
            frame = _clean(frame)
            if not frame.empty:
                out[t] = frame
    elif len(tickers) == 1:
        frame = _clean(raw)
        if not frame.empty:
            out[tickers[0]] = frame
    return out


def download(tickers: List[str], period: str, interval: str) -> Dict[str, pd.DataFrame]:
    raw = yf.download(
        tickers if len(tickers) > 1 else tickers[0],
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=True,
        group_by="ticker",
        threads=True,
    )
    return split_download(raw, tickers)


def _ttl_for(interval: str) -> int:
    return settings.quote_cache_ttl if interval in INTRADAY_INTERVALS else settings.cache_ttl


def fetch_stock_data(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
    min_rows: Optional[int] = None,
) -> pd.DataFrame:
    """
    Fetch OHLCV history for one ticker, cached per (ticker, period, interval).

    Raises ValueError when the ticker is invalid, unknown, or has fewer than `min_rows` rows.
    """
    ticker = validate_ticker(ticker)
    if period not in VALID_PERIODS:
        raise ValueError(f"Invalid period. Use one of: {', '.join(sorted(VALID_PERIODS))}")
    if interval not in VALID_INTERVALS:
        raise ValueError(f"Invalid interval. Use one of: {', '.join(sorted(VALID_INTERVALS))}")

    key = f"{ticker}_{period}_{interval}"
    data = cache.get(key)
    if data is None:
        try:
            logger.info("Downloading %s period=%s interval=%s", ticker, period, interval)
            data = download([ticker], period, interval).get(ticker)
        except Exception as e:  # network / Yahoo errors
            logger.error("Error fetching %s: %s", ticker, e)
            raise ConnectionError(f"Could not reach Yahoo Finance for {ticker}: {e}") from e
        if data is None or data.empty:
            raise ValueError(f"No data found for ticker {ticker}. Check the symbol and try again.")
        cache.set(key, data, _ttl_for(interval))

    if min_rows is not None and len(data) < min_rows:
        raise ValueError(
            f"Insufficient historical data for {ticker}. "
            f"Need at least {min_rows} trading days, got {len(data)}."
        )
    return data.copy()


def format_date(ts: pd.Timestamp, interval: str) -> str:
    if interval in INTRADAY_INTERVALS:
        return pd.Timestamp(ts).strftime("%Y-%m-%d %H:%M")
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def format_ohlcv_for_response(data: pd.DataFrame, interval: str = "1d") -> list:
    return [
        {
            "date": format_date(idx, interval),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": int(row["Volume"]),
        }
        for idx, row in data.iterrows()
    ]


def get_last_n_days(data: pd.DataFrame, n: int = 90) -> pd.DataFrame:
    return data.tail(n)


def check_sufficient_data_for_training(data: pd.DataFrame) -> bool:
    return len(data) >= settings.min_history
