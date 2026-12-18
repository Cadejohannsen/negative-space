"""News must only reach forecasts made after it was published (no look-ahead)."""
from datetime import date, datetime, timezone

import pytest
from zoneinfo import ZoneInfo

from app.services.market_hours import is_early_close, is_trading_day, session_close, session_for
from app.services.news_features import session_of_article, session_of_utc_day

ET = ZoneInfo("America/New_York")


def et(*args):
    return datetime(*args, tzinfo=ET)


def test_before_close_counts_for_same_day():
    # Thursday Nov 12, 2026, one minute before the close
    assert session_of_article(et(2026, 11, 12, 15, 59)) == date(2026, 11, 12)


def test_after_close_rolls_to_next_day():
    assert session_of_article(et(2026, 11, 12, 16, 1)) == date(2026, 11, 13)


def test_exactly_at_close_rolls_forward():
    assert session_of_article(et(2026, 11, 12, 16, 0)) == date(2026, 11, 13)


def test_friday_evening_rolls_to_monday():
    assert session_of_article(et(2026, 11, 13, 18, 30)) == date(2026, 11, 16)


def test_weekend_rolls_to_monday():
    assert session_of_article(et(2026, 11, 14, 11, 0)) == date(2026, 11, 16)


def test_holiday_rolls_to_next_trading_day():
    # Thanksgiving, Thursday Nov 26, 2026: market closed all day
    assert not is_trading_day(date(2026, 11, 26))
    assert session_of_article(et(2026, 11, 26, 10, 0)) == date(2026, 11, 27)


def test_early_close_day_uses_1pm():
    # The day after Thanksgiving closes at 1:00 p.m. ET
    friday = date(2026, 11, 27)
    assert is_early_close(friday)
    assert session_close(friday).hour == 13
    assert session_of_article(et(2026, 11, 27, 12, 59)) == friday
    assert session_of_article(et(2026, 11, 27, 14, 0)) == date(2026, 11, 30)


def test_utc_timestamps_are_converted():
    # 20:59 UTC = 3:59 p.m. EST (UTC-5) in November
    assert session_of_article(datetime(2026, 11, 12, 20, 59, tzinfo=timezone.utc)) == date(2026, 11, 12)
    assert session_of_article(datetime(2026, 11, 12, 21, 1, tzinfo=timezone.utc)) == date(2026, 11, 13)


def test_naive_timestamps_are_rejected():
    with pytest.raises(ValueError):
        session_for(datetime(2026, 11, 12, 15, 0))


def test_utc_day_of_news_is_used_the_next_session():
    # A UTC day ends at 7 or 8 p.m. ET, after the close, so it can't feed the same day's forecast.
    assert session_of_utc_day(date(2026, 11, 11)) == date(2026, 11, 12)
    assert session_of_utc_day(date(2026, 11, 12)) == date(2026, 11, 13)
    # Friday, Saturday and Sunday all reach Monday first
    for d in (13, 14, 15):
        assert session_of_utc_day(date(2026, 11, d)) == date(2026, 11, 16)
    # Summer time (UTC-4): still after the close
    assert session_of_utc_day(date(2026, 7, 1)) == date(2026, 7, 2)


def test_calendar_special_cases():
    assert is_trading_day(date(2021, 12, 31))  # Saturday New Year is not observed on Friday
    assert not is_trading_day(date(2025, 1, 9))  # national day of mourning
