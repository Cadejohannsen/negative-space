"""
Turn stored news into the four model inputs, without look-ahead.

Each piece of news is assigned to the first trading session whose forecast is made
after the news became available (market_hours.session_for). Forecasts are made after
the close, so news from before the 4:00 p.m. ET close (1:00 p.m. on early-close days)
counts for that day, and anything later, or on a weekend or holiday, rolls forward.

GDELT reports news per UTC day. A UTC day ends at midnight UTC, which is 7 or 8 p.m.
ET, after the close, so that whole day can only be used from the next session on.
That makes the features one day later than they could be with timestamps per
article, but never early.

Features per (stock, session):
    news_sent_1d   average tone of the articles assigned to the session
    news_sent_3d   average tone over this and the two previous sessions
    news_count_1d  number of those articles
    news_missing   1 when the news was fetched and there were no articles, else 0
A session whose news was not fetched (or failed to fetch) gets NaN in all four,
so "unknown" is never confused with "no news".
"""
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from typing import Iterable, List

import numpy as np
import pandas as pd

from app.services.market_hours import session_for

NEWS_FEATURES = ["news_sent_1d", "news_sent_3d", "news_count_1d", "news_missing"]


@lru_cache(maxsize=20000)
def session_of_utc_day(day: date) -> date:
    """The session that may first use news from UTC day `day` (available at its end)."""
    end_of_day = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=timezone.utc)
    return session_for(end_of_day)


def session_of_article(published_at: datetime) -> date:
    """For sources with a timestamp per article (published_at must be timezone-aware)."""
    return session_for(published_at)


def build_news_features(daily: pd.DataFrame, sessions: Iterable) -> pd.DataFrame:
    """
    `daily`: stored rows for one stock (day, articles, tone).
    `sessions`: the trading days to build features for (e.g. a price index).
    Returns a frame indexed like `sessions` with NEWS_FEATURES.
    """
    index = pd.Index(list(sessions))
    session_days: List[date] = [pd.Timestamp(s).date() for s in index]
    out = pd.DataFrame(np.nan, index=index, columns=NEWS_FEATURES)
    if daily is None or daily.empty or not session_days:
        return out

    stored = {d: (int(a), (float(t) if t is not None and not pd.isna(t) else None))
              for d, a, t in zip(daily["day"], daily["articles"], daily["tone"])}

    # Every UTC day that feeds any of these sessions, and whether it was stored.
    expected, articles, tone_sum = {}, {}, {}
    day = min(session_days) - timedelta(days=10)
    last = max(session_days)
    while day <= last:
        s = session_of_utc_day(day)
        if s <= last:
            expected.setdefault(s, []).append(day)
        day += timedelta(days=1)

    per_session = []
    for s in session_days:
        days = expected.get(s, [])
        if not days or any(d not in stored for d in days):
            per_session.append((np.nan, np.nan))  # not fetched: unknown
            continue
        n = sum(stored[d][0] for d in days)
        t = sum(stored[d][0] * stored[d][1] for d in days if stored[d][0] > 0 and stored[d][1] is not None)
        per_session.append((n, t))

    n = np.array([p[0] for p in per_session], dtype=float)
    t = np.array([p[1] for p in per_session], dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["news_count_1d"] = n
        out["news_missing"] = np.where(np.isnan(n), np.nan, (n == 0).astype(float))
        out["news_sent_1d"] = np.where(n > 0, t / n, np.nan)
        n3 = pd.Series(n).rolling(3, min_periods=3).sum().to_numpy()  # NaN if any of the 3 is unknown
        t3 = pd.Series(t).rolling(3, min_periods=3).sum().to_numpy()
        out["news_sent_3d"] = np.where(n3 > 0, t3 / n3, np.nan)
    return out
