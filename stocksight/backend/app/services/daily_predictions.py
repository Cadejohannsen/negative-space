"""
Daily AI predictions.

After each trading session closes, about 10 years of daily bars are downloaded from
Yahoo Finance, the pooled model (services/pooled_model.py) is retrained, and 1-day and
5-day forecasts are stored for every stock. Earlier forecasts are scored against the
closes that actually happened, which builds a public track record.
"""
import asyncio
import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from app.config import DAILY_UNIVERSE, get_settings
from app.db import get_conn
from app.services import data_service, news_service, pooled_model
from app.services.market_hours import drop_incomplete_bar, last_completed_session

logger = logging.getLogger(__name__)
settings = get_settings()

# With USE_NEWS_FEATURES on, forecasts are stored under their own model name, so the
# news version builds its own track record next to the price-only one.
MODEL_NAME = pooled_model.MODEL_NAME_NEWS if settings.use_news_features else pooled_model.MODEL_NAME
REPORT_PATH = Path(settings.database_path).parent / "model_report.json"

_run_lock = threading.Lock()
status = {"running": False, "last_run": None, "last_error": None}


def tickers_to_forecast() -> List[str]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ticker, COUNT(*) AS n FROM watchlist GROUP BY ticker ORDER BY n DESC LIMIT ?",
            (settings.max_watchlist_tickers_in_daily_run,),
        ).fetchall()
    out = list(DAILY_UNIVERSE)
    out.extend(r["ticker"] for r in rows if r["ticker"] not in out and not r["ticker"].startswith("^"))
    return out


def latest_as_of_date(model: Optional[str] = MODEL_NAME) -> Optional[str]:
    """Newest forecast date for `model` (None = any model)."""
    with get_conn() as conn:
        if model is None:
            row = conn.execute("SELECT MAX(as_of_date) AS d FROM daily_predictions").fetchone()
        else:
            row = conn.execute("SELECT MAX(as_of_date) AS d FROM daily_predictions WHERE model = ?", (model,)).fetchone()
    return row["d"] if row else None


def is_up_to_date() -> bool:
    latest = latest_as_of_date()
    return latest is not None and latest >= last_completed_session().isoformat()


def _score_past_predictions(frames: Dict[str, pd.DataFrame]) -> int:
    """Fill in actual closes 1 and 5 sessions after each stored forecast (every model)."""
    updated = 0
    with get_conn() as conn:
        pending = conn.execute(
            "SELECT id, ticker, as_of_date, actual_1d, actual_5d FROM daily_predictions "
            "WHERE actual_1d IS NULL OR actual_5d IS NULL"
        ).fetchall()
        for row in pending:
            frame = frames.get(row["ticker"])
            if frame is None:
                continue
            dates = [f"{pd.Timestamp(d):%Y-%m-%d}" for d in frame.index]
            if row["as_of_date"] not in dates:
                continue
            pos = dates.index(row["as_of_date"])
            a1 = float(frame["Close"].iloc[pos + 1]) if pos + 1 < len(frame) else None
            a5 = float(frame["Close"].iloc[pos + 5]) if pos + 5 < len(frame) else None
            if a1 is not None or a5 is not None:
                conn.execute(
                    "UPDATE daily_predictions SET actual_1d = COALESCE(actual_1d, ?), "
                    "actual_5d = COALESCE(actual_5d, ?) WHERE id = ?",
                    (a1, a5, row["id"]),
                )
                updated += 1
    return updated


def _save_report(report: dict) -> None:
    try:
        REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except OSError as e:
        logger.warning("Could not save model report: %s", e)


def load_report() -> Optional[dict]:
    try:
        return json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def run_daily_predictions(force: bool = False) -> dict:
    """Download fresh data, retrain, forecast every ticker, store results. Safe to call repeatedly."""
    if not _run_lock.acquire(blocking=False):
        return {"started": False, "reason": "A run is already in progress"}
    status["running"] = True
    status["last_error"] = None
    created = 0
    try:
        tickers = tickers_to_forecast()
        download = tickers + [t for t in pooled_model.MARKET_TICKERS if t not in tickers]
        logger.info("Daily predictions: downloading %d tickers", len(download))
        frames = data_service.download(download, period=settings.daily_training_period, interval="1d")
        frames = {t: drop_incomplete_bar(f) for t, f in frames.items()}
        missing = [t for t in pooled_model.MARKET_TICKERS if t not in frames]
        if missing:
            raise RuntimeError(f"Market data missing for {', '.join(missing)}")
        scored = _score_past_predictions(frames)

        news = None
        if settings.use_news_features:
            fetched = news_service.update(tickers)
            if fetched["failed"]:
                logger.error("News missing for %s; their news inputs stay empty today", ", ".join(fetched["failed"]))
            news = news_service.load_daily(tickers)

        bundle = pooled_model.train(frames, [t for t in DAILY_UNIVERSE if t in frames], news)
        report = pooled_model.report(bundle)
        report["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _save_report(report)
        overall_1d = bundle.horizons[1].validation

        for row in pooled_model.forecast(bundle, frames, tickers, news):
            if not force:
                with get_conn() as conn:
                    exists = conn.execute(
                        "SELECT 1 FROM daily_predictions WHERE ticker=? AND as_of_date=? AND model=?",
                        (row["ticker"], row["as_of_date"], MODEL_NAME),
                    ).fetchone()
                if exists:
                    continue
            # Stocks outside the training set get the model's overall validation numbers.
            acc = bundle.per_ticker_accuracy.get(row["ticker"], overall_1d["accuracy"])
            base = bundle.per_ticker_baseline.get(row["ticker"], overall_1d["always_up"])
            row.update(model=MODEL_NAME, backtest_dir_accuracy=acc, beats_baseline=int(acc > base))
            with get_conn() as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO daily_predictions
                       (ticker, as_of_date, model, last_close, pred_1d, pred_5d, lower_5d, upper_5d,
                        expected_return_1d, expected_return_5d, signal, backtest_dir_accuracy, beats_baseline,
                        prob_up_1d, prob_up_5d)
                       VALUES (:ticker, :as_of_date, :model, :last_close, :pred_1d, :pred_5d, :lower_5d, :upper_5d,
                        :expected_return_1d, :expected_return_5d, :signal, :backtest_dir_accuracy, :beats_baseline,
                        :prob_up_1d, :prob_up_5d)""",
                    row,
                )
            created += 1
        logger.info("Daily predictions: %d new forecasts, %d past forecasts scored", created, scored)
        return {"started": True, "created": created, "scored": scored}
    except Exception as e:
        logger.exception("Daily prediction run failed")
        status["last_error"] = str(e)
        return {"started": True, "error": str(e)}
    finally:
        status["running"] = False
        status["last_run"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _run_lock.release()


async def scheduler_loop() -> None:
    """Check periodically; run once per completed trading session."""
    interval = max(1, settings.scheduler_check_minutes) * 60
    await asyncio.sleep(5)  # let the server finish starting
    while True:
        try:
            if not is_up_to_date():
                await asyncio.to_thread(run_daily_predictions)
        except Exception:
            logger.exception("Scheduler check failed")
        await asyncio.sleep(interval)


def _row_to_dict(r) -> dict:
    d = dict(r)
    d["beats_baseline"] = bool(d["beats_baseline"])
    return d


def _shown_model() -> Optional[str]:
    """The current model once it has forecasts; until then, whichever model ran last."""
    if latest_as_of_date(MODEL_NAME):
        return MODEL_NAME
    with get_conn() as conn:
        row = conn.execute("SELECT model FROM daily_predictions ORDER BY as_of_date DESC, id DESC LIMIT 1").fetchone()
    return row["model"] if row else None


def get_latest_predictions() -> dict:
    model = _shown_model()
    rows, generated, latest = [], None, None
    if model:
        latest = latest_as_of_date(model)
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM daily_predictions WHERE as_of_date = ? AND model = ? ORDER BY expected_return_5d DESC",
                (latest, model),
            ).fetchall()
        generated = max(r["created_at"] for r in rows) if rows else None
    return {
        "as_of_date": latest,
        "generated_at": generated,
        "running": status["running"],
        "predictions": [_row_to_dict(r) for r in rows],
    }


def get_predictions_for(ticker: str, limit: int = 30) -> List[dict]:
    """One forecast per day for this stock, preferring the current model on days both ran."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM daily_predictions WHERE ticker = ? "
            "ORDER BY as_of_date DESC, CASE WHEN model = ? THEN 0 ELSE 1 END",
            (ticker, MODEL_NAME),
        ).fetchall()
    out, seen = [], set()
    for r in rows:
        if r["as_of_date"] in seen:
            continue
        seen.add(r["as_of_date"])
        out.append(_row_to_dict(r))
        if len(out) >= limit:
            break
    return out


# ------------------------------------------------------------------ track record
def _pct(n: float, d: int) -> Optional[float]:
    return round(n / d * 100, 1) if d else None


def _hit(pred: float, actual: float, base: float) -> bool:
    return (pred - base) * (actual - base) > 0


def _stats(rows: List[dict]) -> dict:
    """Hit rates for one model, next to the "always predict up" baseline on the same forecasts."""
    one = [r for r in rows if r["actual_1d"] is not None]
    five = [r for r in rows if r["actual_5d"] is not None]
    calls = [r for r in five if r["signal"] in ("Bullish", "Bearish")]
    called_right = sum((r["actual_5d"] > r["last_close"]) == (r["signal"] == "Bullish") for r in calls)
    return {
        "evaluated_1d": len(one),
        "hit_rate_1d": _pct(sum(_hit(r["pred_1d"], r["actual_1d"], r["last_close"]) for r in one), len(one)),
        "always_up_1d": _pct(sum(r["actual_1d"] > r["last_close"] for r in one), len(one)),
        "evaluated_5d": len(five),
        "hit_rate_5d": _pct(sum(_hit(r["pred_5d"], r["actual_5d"], r["last_close"]) for r in five), len(five)),
        "always_up_5d": _pct(sum(r["actual_5d"] > r["last_close"] for r in five), len(five)),
        "within_band_5d": _pct(sum(r["lower_5d"] <= r["actual_5d"] <= r["upper_5d"] for r in five), len(five)),
        "signal_calls_5d": len(calls),
        "signal_hit_rate_5d": _pct(called_right, len(calls)),
    }


def get_track_record(limit: int = 60) -> dict:
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM daily_predictions WHERE actual_1d IS NOT NULL ORDER BY as_of_date DESC, ticker"
        ).fetchall()]

    by_model: Dict[str, List[dict]] = {}
    for r in rows:
        by_model.setdefault(r["model"], []).append(r)
    current = by_model.get(MODEL_NAME, [])
    earlier = [
        {"model": m, "first_date": min(r["as_of_date"] for r in rs), "last_date": max(r["as_of_date"] for r in rs),
         **_stats(rs)}
        for m, rs in by_model.items() if m != MODEL_NAME
    ]
    return {
        "model": MODEL_NAME,
        **_stats(current),
        "backtest": load_report(),
        "earlier_models": earlier,
        "recent": [_row_to_dict(r) for r in rows[:limit]],
    }
