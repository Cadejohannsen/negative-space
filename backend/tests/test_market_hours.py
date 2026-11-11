from datetime import date, datetime

import pandas as pd

from app.services.market_hours import (
    ET, drop_incomplete_bar, is_trading_day, last_completed_session, market_status, next_trading_days,
)


def test_holidays_and_weekends_are_not_trading_days():
    assert not is_trading_day(date(2026, 12, 25))  # Christmas
    assert not is_trading_day(date(2026, 11, 26))  # Thanksgiving
    assert not is_trading_day(date(2026, 4, 3))    # Good Friday
    assert not is_trading_day(date(2026, 10, 31))  # Saturday
    assert is_trading_day(date(2026, 10, 30))


def test_next_trading_days_skips_weekend_and_holiday():
    days = next_trading_days(date(2026, 11, 25), 3)  # Wed before Thanksgiving
    assert days == [date(2026, 11, 27), date(2026, 11, 30), date(2026, 12, 1)]


def test_market_status_labels():
    assert market_status(datetime(2026, 10, 30, 10, 0, tzinfo=ET))["is_open"]
    assert market_status(datetime(2026, 10, 30, 8, 0, tzinfo=ET))["label"] == "Pre-market"
    assert market_status(datetime(2026, 10, 30, 17, 0, tzinfo=ET))["label"] == "After hours"
    assert "weekend" in market_status(datetime(2026, 10, 31, 12, 0, tzinfo=ET))["label"]


def test_incomplete_bar_is_dropped_during_session():
    idx = pd.to_datetime(["2026-10-28", "2026-10-29", "2026-10-30"])
    df = pd.DataFrame({"Close": [1.0, 2.0, 3.0]}, index=idx)
    during = datetime(2026, 10, 30, 11, 0, tzinfo=ET)
    after = datetime(2026, 10, 30, 17, 0, tzinfo=ET)
    assert last_completed_session(during) == date(2026, 10, 29)
    assert len(drop_incomplete_bar(df, during)) == 2
    assert len(drop_incomplete_bar(df, after)) == 3
