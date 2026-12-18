"""Tests for the pooled daily model and the per-model track record."""
import numpy as np
import pandas as pd
import pytest

from app.services import daily_predictions, pooled_model


def _fake_prices(seed: int, days: int = 900, drift: float = 0.0004) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2022-01-03", periods=days)
    close = 100 * np.exp(np.cumsum(drift + 0.015 * rng.standard_normal(days)))
    open_ = close * (1 + 0.003 * rng.standard_normal(days))
    return pd.DataFrame({
        "Open": open_,
        "High": np.maximum(open_, close) * 1.005,
        "Low": np.minimum(open_, close) * 0.995,
        "Close": close,
        "Volume": rng.integers(1_000_000, 5_000_000, days).astype(float),
    }, index=idx)


@pytest.fixture(scope="module")
def frames():
    out = {f"S{i}": _fake_prices(i) for i in range(6)}
    out["^GSPC"] = _fake_prices(100)
    vix = _fake_prices(101, drift=0.0)
    vix["Close"] = 15 + 5 * np.abs(np.sin(np.arange(len(vix)) / 30))
    out["^VIX"] = vix
    return out


def test_features_use_only_past_data(frames):
    """Features for a day must not change when later days are added."""
    market = pooled_model.market_features(frames["^GSPC"], frames["^VIX"])
    full = pooled_model.stock_features(frames["S0"], market)
    cut = 600
    market_cut = pooled_model.market_features(frames["^GSPC"].iloc[:cut], frames["^VIX"].iloc[:cut])
    partial = pooled_model.stock_features(frames["S0"].iloc[:cut], market_cut)
    day = partial.index[-1]
    pd.testing.assert_series_equal(full.loc[day, pooled_model.FEATURES], partial.loc[day, pooled_model.FEATURES],
                                   check_names=False)


def test_targets_are_forward_returns(frames):
    panel = pooled_model.build_panel(frames, ["S0"])
    close = frames["S0"]["Close"]
    assert panel["y1"].iloc[10] == pytest.approx(close.iloc[11] / close.iloc[10] - 1)
    assert panel["y5"].iloc[10] == pytest.approx(close.iloc[15] / close.iloc[10] - 1)
    assert not set(pooled_model.FEATURES) & {"y1", "y5", "close"}


def test_train_and_forecast(frames):
    tickers = [f"S{i}" for i in range(6)]
    bundle = pooled_model.train(frames, tickers)
    assert set(bundle.horizons) == {1, 5}
    for hm in bundle.horizons.values():
        assert hm.validation["forecasts"] > 0
        assert 0 <= hm.validation["accuracy"] <= 100
        assert hm.range_k > 0

    rows = pooled_model.forecast(bundle, frames, tickers + ["^GSPC"])
    assert [r["ticker"] for r in rows] == tickers  # market index is never forecast
    for r in rows:
        assert 0 < r["prob_up_1d"] < 1 and 0 < r["prob_up_5d"] < 1
        assert r["lower_5d"] < r["pred_5d"] < r["upper_5d"]
        # the price call must point the same way as the probability
        assert (r["pred_1d"] > r["last_close"]) == (r["prob_up_1d"] > 0.5)
        assert r["signal"] == pooled_model.classify_signal(r["prob_up_5d"])


def test_classify_signal():
    assert pooled_model.classify_signal(0.60) == "Bullish"
    assert pooled_model.classify_signal(0.40) == "Bearish"
    assert pooled_model.classify_signal(0.52) == "Neutral"


def test_track_record_stats_and_baseline():
    rows = [
        # predicted up, went up; Bullish call right
        dict(pred_1d=101, actual_1d=102, pred_5d=103, actual_5d=104, last_close=100, lower_5d=95, upper_5d=105,
             signal="Bullish"),
        # predicted up, went down; Neutral (not a call); outside the range
        dict(pred_1d=101, actual_1d=99, pred_5d=101, actual_5d=90, last_close=100, lower_5d=95, upper_5d=105,
             signal="Neutral"),
    ]
    s = daily_predictions._stats(rows)
    assert s["hit_rate_1d"] == 50.0 and s["always_up_1d"] == 50.0
    assert s["hit_rate_5d"] == 50.0 and s["within_band_5d"] == 50.0
    assert s["signal_calls_5d"] == 1 and s["signal_hit_rate_5d"] == 100.0
