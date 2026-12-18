"""
News volume and sentiment from GDELT, cached in SQLite.

GDELT (gdeltproject.org) monitors news worldwide and scores the tone of every
article it sees. Its DOC 2.0 API needs no key and, in timeline mode, returns per
UTC day the number of matching articles and their average tone, back to
2017-01-01. That is used here instead of downloading headlines one by one: the
free headline modes cap each request at 250 articles and allow one request every
5 seconds, which would take over a day per year of history for 30 stocks.

Rules this module keeps:
  * Only finished UTC days are stored, so a partial day is never cached.
  * Each day is fetched once; later runs fetch only the days after the last one stored.
  * Failures are logged loudly and recorded in news_fetch_log. Nothing is stored for
    days that failed, so their features stay empty. No value is ever invented.

The source sits behind `fetch_daily`, so another provider (for example headlines
scored with VADER or FinBERT) can replace it as long as it returns the same columns.
"""
import logging
import threading
import time
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional

import pandas as pd
import requests

from app.config import get_settings
from app.db import get_conn
from app.services.news_queries import query_for

logger = logging.getLogger(__name__)
settings = get_settings()

SOURCE = "gdelt"
GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"

_request_lock = threading.Lock()
_last_request = 0.0


class NewsFetchError(RuntimeError):
    pass


def _get(params: dict) -> dict:
    """One GDELT request, spaced and retried on rate limits. Raises NewsFetchError."""
    global _last_request
    last_error = "no attempt made"
    for attempt in range(1, settings.news_max_retries + 1):
        with _request_lock:
            wait = settings.news_request_spacing - (time.monotonic() - _last_request)
            if wait > 0:
                time.sleep(wait)
            try:
                resp = requests.get(GDELT_URL, params=params, timeout=120)
            except requests.RequestException as e:
                resp, last_error = None, f"network error: {e}"
            _last_request = time.monotonic()
        if resp is not None:
            body = resp.text.strip()
            if resp.status_code == 200 and body.startswith("{"):
                return resp.json()
            last_error = f"HTTP {resp.status_code}: {body[:120]}"
        backoff = settings.news_request_spacing * attempt
        logger.warning("GDELT request failed (attempt %d/%d): %s; retrying in %.0fs",
                       attempt, settings.news_max_retries, last_error, backoff)
        time.sleep(backoff)
    raise NewsFetchError(last_error)


def _series(query: str, mode: str, start: date, end: date) -> Dict[str, dict]:
    data = _get({
        "query": query, "mode": mode, "format": "json",
        "startdatetime": f"{start:%Y%m%d}000000",
        "enddatetime": f"{end + timedelta(days=1):%Y%m%d}000000",
    })
    timeline = data.get("timeline") or []
    if not timeline:
        return {}
    return {p["date"][:8]: p for p in timeline[0].get("data", [])}


def fetch_daily(ticker: str, start: date, end: date) -> pd.DataFrame:
    """
    Articles and average tone per UTC day from `start` to `end` inclusive.

    A day appears only if GDELT was monitoring news that day (its total article
    count, `norm`, is above zero). Days GDELT has no record of are left out, so
    they read as unknown rather than as "no news".
    """
    query = query_for(ticker)
    if query is None:
        raise NewsFetchError(f"no news search terms for {ticker}")
    counts = _series(query, "timelinevolraw", start, end)
    tones = _series(query, "timelinetone", start, end)
    if not counts:
        raise NewsFetchError(f"GDELT returned no timeline for {ticker} {start}..{end}")
    rows, gaps = [], 0
    d = start
    while d <= end:
        point = counts.get(f"{d:%Y%m%d}")
        if point is None or not point.get("norm"):
            gaps += 1
        else:
            n = int(point["value"])
            tone = tones.get(f"{d:%Y%m%d}", {}).get("value")
            rows.append({"day": d.isoformat(), "articles": n, "tone": float(tone) if n > 0 and tone is not None else None})
        d += timedelta(days=1)
    if gaps:
        logger.warning("GDELT has no record for %d of the days %s..%s for %s; they stay empty", gaps, start, end, ticker)
    return pd.DataFrame(rows, columns=["day", "articles", "tone"])


def _log(ticker: str, start: date, end: date, status: str, message: Optional[str] = None) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO news_fetch_log (ticker, source, start_day, end_day, status, message) VALUES (?, ?, ?, ?, ?, ?)",
            (ticker, SOURCE, start.isoformat(), end.isoformat(), status, message),
        )


def last_stored_day(ticker: str) -> Optional[date]:
    with get_conn() as conn:
        row = conn.execute("SELECT MAX(day) AS d FROM news_daily WHERE ticker = ? AND source = ?",
                           (ticker, SOURCE)).fetchone()
    return date.fromisoformat(row["d"]) if row and row["d"] else None


def update(tickers: Iterable[str], start: Optional[date] = None, now: Optional[datetime] = None) -> dict:
    """
    Fetch and store every finished UTC day not yet stored, for each ticker.
    Returns {"ok": [...], "failed": {ticker: reason}, "skipped": [...]}.
    """
    now = now or datetime.now(timezone.utc)
    last_complete = now.astimezone(timezone.utc).date() - timedelta(days=1)  # today's UTC day is still running
    first = start or date.fromisoformat(settings.news_history_start)
    result = {"ok": [], "failed": {}, "skipped": []}
    for ticker in tickers:
        if query_for(ticker) is None:
            result["skipped"].append(ticker)
            continue
        stored = last_stored_day(ticker)
        begin = max(first, stored + timedelta(days=1)) if stored else first
        if begin > last_complete:
            result["ok"].append(ticker)
            continue
        try:
            frame = fetch_daily(ticker, begin, last_complete)
        except NewsFetchError as e:
            logger.error("News fetch FAILED for %s %s..%s: %s. Its news features stay empty for these days.",
                         ticker, begin, last_complete, e)
            _log(ticker, begin, last_complete, "failed", str(e))
            result["failed"][ticker] = str(e)
            continue
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with get_conn() as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO news_daily (ticker, day, source, articles, tone, fetched_at) VALUES (?, ?, ?, ?, ?, ?)",
                [(ticker, r.day, SOURCE, int(r.articles), None if pd.isna(r.tone) else float(r.tone), stamp)
                 for r in frame.itertuples()],
            )
        _log(ticker, begin, last_complete, "ok", f"{len(frame)} days, {int(frame.articles.sum())} articles")
        logger.info("News stored for %s: %s..%s (%d days)", ticker, begin, last_complete, len(frame))
        result["ok"].append(ticker)
    return result


def load_daily(tickers: Iterable[str]) -> Dict[str, pd.DataFrame]:
    """Stored rows per ticker: columns day (date), articles, tone."""
    tickers = list(tickers)
    if not tickers:
        return {}
    marks = ",".join("?" * len(tickers))
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT ticker, day, articles, tone FROM news_daily WHERE source = ? AND ticker IN ({marks}) ORDER BY day",
            (SOURCE, *tickers),
        ).fetchall()
    out: Dict[str, List[dict]] = {}
    for r in rows:
        out.setdefault(r["ticker"], []).append({"day": date.fromisoformat(r["day"]), "articles": r["articles"], "tone": r["tone"]})
    return {t: pd.DataFrame(v) for t, v in out.items()}
