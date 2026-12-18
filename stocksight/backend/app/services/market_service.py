"""Live quotes, ticker search and market overview, all sourced from Yahoo Finance."""
import logging
import math
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import pandas as pd
import yfinance as yf

from app.config import MARKET_INDICES
from app.services import data_service
from app.services.data_service import cache, validate_ticker
from app.services.market_hours import market_status

logger = logging.getLogger(__name__)

KNOWN_NAMES: Dict[str, str] = {
    **MARKET_INDICES,
    "SPY": "SPDR S&P 500 ETF", "QQQ": "Invesco QQQ Trust", "AAPL": "Apple", "MSFT": "Microsoft",
    "NVDA": "NVIDIA", "GOOGL": "Alphabet", "AMZN": "Amazon", "META": "Meta Platforms", "TSLA": "Tesla",
    "AVGO": "Broadcom", "BRK-B": "Berkshire Hathaway", "JPM": "JPMorgan Chase", "V": "Visa",
    "MA": "Mastercard", "UNH": "UnitedHealth", "XOM": "Exxon Mobil", "JNJ": "Johnson & Johnson",
    "WMT": "Walmart", "PG": "Procter & Gamble", "HD": "Home Depot", "COST": "Costco", "NFLX": "Netflix",
    "AMD": "AMD", "DIS": "Disney", "BAC": "Bank of America", "KO": "Coca-Cola", "PEP": "PepsiCo",
    "CRM": "Salesforce", "ORCL": "Oracle", "ADBE": "Adobe",
}
SEARCH_TYPES = {"EQUITY", "ETF", "INDEX", "MUTUALFUND", "CRYPTOCURRENCY"}


def _num(value) -> Optional[float]:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def _quote_from_frame(ticker: str, frame: pd.DataFrame) -> dict:
    last = frame.iloc[-1]
    price = float(last["Close"])
    prev = float(frame["Close"].iloc[-2]) if len(frame) > 1 else None
    change = price - prev if prev else None
    return {
        "ticker": ticker,
        "name": KNOWN_NAMES.get(ticker),
        "price": price,
        "previous_close": prev,
        "change": change,
        "change_percent": (change / prev * 100) if prev else None,
        "open": _num(last.get("Open")),
        "day_high": _num(last.get("High")),
        "day_low": _num(last.get("Low")),
        "volume": int(last["Volume"]) if _num(last.get("Volume")) is not None else None,
        "as_of": pd.Timestamp(frame.index[-1]).strftime("%Y-%m-%d"),
        "sparkline": [round(float(x), 4) for x in frame["Close"].tail(30)],
    }


def get_quotes(tickers: List[str]) -> Tuple[List[dict], Dict[str, str]]:
    """Latest daily bar for many tickers using a single batched Yahoo request."""
    clean, errors = [], {}
    for t in tickers:
        try:
            v = validate_ticker(t)
            if v not in clean:
                clean.append(v)
        except ValueError as e:
            errors[t] = str(e)

    quotes: Dict[str, dict] = {}
    missing = []
    for t in clean:
        hit = cache.get(f"quote_{t}")
        if hit is not None:
            quotes[t] = hit
        else:
            missing.append(t)

    if missing:
        try:
            frames = data_service.download(missing, period="3mo", interval="1d")
        except Exception as e:
            logger.error("Quote download failed: %s", e)
            frames = {}
            for t in missing:
                errors[t] = "Could not reach Yahoo Finance"
        for t in missing:
            frame = frames.get(t)
            if frame is None or frame.empty:
                errors.setdefault(t, "No data found for this symbol")
                continue
            q = _quote_from_frame(t, frame)
            cache.set(f"quote_{t}", q, data_service.settings.quote_cache_ttl)
            quotes[t] = q

    return [quotes[t] for t in clean if t in quotes], errors


def get_quote_detail(ticker: str) -> dict:
    """One quote plus company name, market cap and 52-week range."""
    ticker = validate_ticker(ticker)
    quotes, errors = get_quotes([ticker])
    if not quotes:
        raise ValueError(errors.get(ticker, f"No data found for ticker {ticker}"))
    quote = dict(quotes[0])

    meta = cache.get(f"meta_{ticker}")
    if meta is None:
        meta = {}
        try:
            tk = yf.Ticker(ticker)
            fi = tk.fast_info
            meta.update(
                market_cap=_num(fi.get("marketCap")),
                currency=fi.get("currency"),
                exchange=fi.get("exchange"),
                year_high=_num(fi.get("yearHigh")),
                year_low=_num(fi.get("yearLow")),
            )
            info = tk.info or {}
            meta["name"] = info.get("longName") or info.get("shortName")
            meta["year_high"] = meta.get("year_high") or _num(info.get("fiftyTwoWeekHigh"))
            meta["year_low"] = meta.get("year_low") or _num(info.get("fiftyTwoWeekLow"))
        except Exception as e:  # metadata is optional, never fail the quote
            logger.warning("Metadata lookup failed for %s: %s", ticker, e)
        cache.set(f"meta_{ticker}", meta, 6 * 3600)

    for key, value in meta.items():
        if value is not None:
            quote[key] = value
    if not quote.get("name"):
        quote["name"] = KNOWN_NAMES.get(ticker, ticker)
    return quote


def search(query: str, limit: int = 8) -> List[dict]:
    query = query.strip()
    if not query:
        return []
    key = f"search_{query.lower()}"
    hit = cache.get(key)
    if hit is not None:
        return hit
    try:
        found = yf.Search(query, max_results=limit * 2, news_count=0).quotes
    except Exception as e:
        logger.error("Search failed for %r: %s", query, e)
        raise ConnectionError("Search is temporarily unavailable") from e
    results = []
    for q in found:
        if q.get("quoteType") not in SEARCH_TYPES or not q.get("symbol"):
            continue
        results.append({
            "symbol": q["symbol"],
            "name": q.get("longname") or q.get("shortname") or q["symbol"],
            "exchange": q.get("exchDisp") or q.get("exchange"),
            "type": q.get("typeDisp") or q.get("quoteType"),
        })
        if len(results) >= limit:
            break
    cache.set(key, results, 3600)
    return results


def market_overview() -> dict:
    indices, _ = get_quotes(list(MARKET_INDICES))
    return {"status": market_status(), "indices": indices}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
