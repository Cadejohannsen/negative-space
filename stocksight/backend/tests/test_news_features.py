"""News inputs: unknown vs no news vs real news, no look-ahead, fetch failures, model wiring."""
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from app.services import news_service, pooled_model
from app.services.news_features import NEWS_FEATURES, build_news_features


def _daily(start: date, end: date, articles=5, tone=1.0, skip=()):
    rows, d = [], start
    while d <= end:
        if d not in skip:
            rows.append({"day": d, "articles": articles, "tone": tone if articles else None})
        d += timedelta(days=1)
    return pd.DataFrame(rows)


SESSIONS = pd.to_datetime(["2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-16"])


def test_features_from_stored_news():
    f = build_news_features(_daily(date(2026, 11, 1), date(2026, 11, 15)), SESSIONS)
    # Tuesday Nov 10 uses UTC day Nov 9 only
    assert f.loc["2026-11-10", "news_count_1d"] == 5
    assert f.loc["2026-11-10", "news_sent_1d"] == pytest.approx(1.0)
    assert f.loc["2026-11-10", "news_missing"] == 0
    # Monday Nov 16 gets Friday, Saturday and Sunday
    assert f.loc["2026-11-16", "news_count_1d"] == 15
    assert f.loc["2026-11-16", "news_sent_3d"] == pytest.approx(1.0)


def test_no_articles_is_not_the_same_as_unknown():
    stored = _daily(date(2026, 11, 1), date(2026, 11, 15), articles=0)
    f = build_news_features(stored, SESSIONS)
    assert (f["news_missing"] == 1).all()
    assert (f["news_count_1d"] == 0).all()
    assert f["news_sent_1d"].isna().all()


def test_unfetched_days_leave_features_empty():
    # Nothing stored for Nov 11 (UTC) -> the Nov 12 session is unknown, not "no news"
    f = build_news_features(_daily(date(2026, 11, 1), date(2026, 11, 15), skip={date(2026, 11, 11)}), SESSIONS)
    assert f.loc["2026-11-12", NEWS_FEATURES].isna().all()
    assert f.loc["2026-11-13", "news_count_1d"] == 5
    assert np.isnan(f.loc["2026-11-13", "news_sent_3d"])  # its 3-day window includes the unknown day
    # Monday needs Sat and Sun too; if they're not stored yet it stays unknown
    f2 = build_news_features(_daily(date(2026, 11, 1), date(2026, 11, 13)), SESSIONS)
    assert f2.loc["2026-11-16", NEWS_FEATURES].isna().all()


def test_later_news_never_changes_earlier_features():
    base = _daily(date(2026, 11, 1), date(2026, 11, 15))
    later = base.copy()
    later.loc[later["day"] >= date(2026, 11, 12), "tone"] = -9.0
    a, b = build_news_features(base, SESSIONS), build_news_features(later, SESSIONS)
    # News from UTC Nov 12 onward is first usable on Nov 13, so Nov 10-12 must not move
    pd.testing.assert_frame_equal(a.loc[:"2026-11-12"], b.loc[:"2026-11-12"])
    assert a.loc["2026-11-13", "news_sent_1d"] != b.loc["2026-11-13", "news_sent_1d"]


def test_no_stored_news_gives_all_nan():
    assert build_news_features(None, SESSIONS).isna().all(axis=None)


def test_fetch_failure_is_logged_and_stores_nothing(monkeypatch, caplog):
    from app.db import get_conn, init_db
    init_db()

    def boom(*a, **k):
        raise news_service.NewsFetchError("HTTP 429: rate limited")

    monkeypatch.setattr(news_service, "fetch_daily", boom)
    with caplog.at_level("ERROR"):
        result = news_service.update(["KO"], start=date(2026, 11, 1))
    assert "KO" in result["failed"]
    assert any("FAILED" in r.message for r in caplog.records)
    with get_conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM news_daily WHERE ticker='KO'").fetchone()[0] == 0
        assert conn.execute("SELECT status FROM news_fetch_log WHERE ticker='KO'").fetchone()[0] == "failed"


def test_gdelt_gaps_are_left_out(monkeypatch):
    def fake_series(query, mode, start, end):
        if mode == "timelinevolraw":
            return {"20261101": {"value": 3, "norm": 1000}, "20261103": {"value": 0, "norm": 900}}
        return {"20261101": {"value": 2.5}}

    monkeypatch.setattr(news_service, "_series", fake_series)
    out = news_service.fetch_daily("KO", date(2026, 11, 1), date(2026, 11, 3))
    assert list(out["day"]) == ["2026-11-01", "2026-11-03"]  # Nov 2 unknown, not zero
    assert out.loc[out.day == "2026-11-03", "tone"].isna().all()


def test_model_trains_and_forecasts_with_news():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2021-01-04", periods=1000)

    def prices(seed):
        r = np.random.default_rng(seed)
        c = 100 * np.exp(np.cumsum(0.0003 + 0.015 * r.standard_normal(len(idx))))
        return pd.DataFrame({"Open": c, "High": c * 1.01, "Low": c * 0.99, "Close": c,
                             "Volume": r.integers(1e6, 5e6, len(idx)).astype(float)}, index=idx)

    frames = {f"S{i}": prices(i) for i in range(4)}
    frames["^GSPC"], frames["^VIX"] = prices(10), prices(11)
    news = {f"S{i}": _daily(date(2023, 6, 1), idx[-1].date(), articles=int(rng.integers(0, 4)), tone=0.5) for i in range(4)}
    bundle = pooled_model.train(frames, list(news), news)
    assert bundle.uses_news and "news_sent_1d" in bundle.horizons[1].features
    rows = pooled_model.forecast(bundle, frames, list(news), news)
    assert len(rows) == 4 and all(0 < r["prob_up_1d"] < 1 for r in rows)
    with pytest.raises(ValueError):
        pooled_model.forecast(bundle, frames, list(news))  # news model without news
    assert pooled_model.report(bundle)["model"] == pooled_model.MODEL_NAME_NEWS
