"""NYSE trading calendar and market open/closed status (US Eastern time)."""
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from typing import List, Optional

import pandas as pd
from pandas.tseries.holiday import (
    AbstractHolidayCalendar,
    GoodFriday,
    Holiday,
    USLaborDay,
    USMartinLutherKingJr,
    USMemorialDay,
    USPresidentsDay,
    USThanksgivingDay,
    nearest_workday,
)
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)
# Yahoo's final daily bar settles a few minutes after the closing bell.
DAILY_BAR_SETTLE = time(16, 20)


class NYSEHolidayCalendar(AbstractHolidayCalendar):
    rules = [
        Holiday("New Year's Day", month=1, day=1, observance=nearest_workday),
        USMartinLutherKingJr,
        USPresidentsDay,
        GoodFriday,
        USMemorialDay,
        Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
        Holiday("Independence Day", month=7, day=4, observance=nearest_workday),
        USLaborDay,
        USThanksgivingDay,
        Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]


@lru_cache(maxsize=8)
def _holidays(year: int) -> frozenset:
    days = NYSEHolidayCalendar().holidays(start=f"{year - 1}-01-01", end=f"{year + 1}-12-31")
    return frozenset(d.date() for d in days)


def now_et() -> datetime:
    return datetime.now(ET)


def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in _holidays(d.year)


def next_trading_days(after: date, count: int) -> List[date]:
    """The `count` trading days strictly after `after`."""
    out, d = [], after
    while len(out) < count:
        d += timedelta(days=1)
        if is_trading_day(d):
            out.append(d)
    return out


def previous_trading_day(before: date) -> date:
    d = before - timedelta(days=1)
    while not is_trading_day(d):
        d -= timedelta(days=1)
    return d


def is_market_open(at: Optional[datetime] = None) -> bool:
    at = at or now_et()
    return is_trading_day(at.date()) and MARKET_OPEN <= at.time() < MARKET_CLOSE


def market_status(at: Optional[datetime] = None) -> dict:
    at = at or now_et()
    today = at.date()
    if is_market_open(at):
        label = "Market open"
    elif not is_trading_day(today):
        label = "Market closed (holiday)" if today.weekday() < 5 else "Market closed (weekend)"
    elif at.time() < MARKET_OPEN:
        label = "Pre-market"
    else:
        label = "After hours"
    return {"is_open": label == "Market open", "label": label, "now_et": at.strftime("%Y-%m-%d %H:%M %Z")}


def last_completed_session(at: Optional[datetime] = None) -> date:
    """Most recent trading day whose closing price is final."""
    at = at or now_et()
    today = at.date()
    if is_trading_day(today) and at.time() >= DAILY_BAR_SETTLE:
        return today
    return previous_trading_day(today)


def drop_incomplete_bar(data: pd.DataFrame, at: Optional[datetime] = None) -> pd.DataFrame:
    """Remove today's still-changing daily bar so only final closes are used."""
    if data.empty:
        return data
    cutoff = last_completed_session(at)
    last = pd.Timestamp(data.index[-1]).date()
    return data.iloc[:-1] if last > cutoff else data
