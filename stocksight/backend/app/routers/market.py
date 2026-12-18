import logging

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import AVAILABLE_MODELS, DEFAULT_HORIZON, DEFAULT_INTERVAL, DEFAULT_MODEL, DEFAULT_PERIOD, MODEL_DESCRIPTIONS, get_settings
from app.db import get_conn
from app.schemas import (
    BaselineMetrics,
    DailyPrediction,
    DailyPredictionsResponse,
    HistoryDataPoint,
    HistoryResponse,
    IndicatorData,
    MarketOverviewResponse,
    ModelInfo,
    ModelMetrics,
    ModelsResponse,
    OHLCVData,
    PredictionDataPoint,
    PredictResponse,
    Quote,
    QuotesResponse,
    SearchResponse,
    TrackRecordResponse,
    WatchlistRequest,
    WatchlistResponse,
)
from app.security import get_current_user
from app.services import daily_predictions, market_service
from app.services.data_service import INTRADAY_INTERVALS, fetch_stock_data, format_date, validate_ticker
from app.services.features import compute_all_features
from app.services.model_service import predict

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/api", tags=["market"])

INDICATOR_COLUMNS = {
    "sma_10": "sma_10", "sma_20": "sma_20", "sma_50": "sma_50", "ema_12": "ema_12", "ema_26": "ema_26",
    "rsi_14": "rsi", "macd_line": "macd_line", "macd_signal": "macd_signal", "macd_histogram": "macd_histogram",
    "bollinger_upper": "bollinger_upper", "bollinger_lower": "bollinger_lower", "bollinger_middle": "bollinger_middle",
    "volatility_10": "volatility_10", "volatility_20": "volatility_20",
}
# Indicators need warm-up rows, so the chart range is fetched with extra history first.
WARMUP_PERIOD = {"1mo": "6mo", "3mo": "1y", "6mo": "1y", "ytd": "2y", "1y": "2y", "2y": "5y", "5y": "10y"}


def _to_http(e: Exception) -> HTTPException:
    if isinstance(e, HTTPException):
        return e
    if isinstance(e, ValueError):
        return HTTPException(status_code=400, detail=str(e))
    if isinstance(e, ConnectionError):
        return HTTPException(status_code=503, detail=str(e))
    logger.exception("Unexpected error")
    return HTTPException(status_code=500, detail=f"Unexpected error: {e}")


def _opt(value):
    return float(value) if pd.notna(value) else None


@router.get("/models", response_model=ModelsResponse)
def get_models():
    return ModelsResponse(models=[ModelInfo(name=n, description=MODEL_DESCRIPTIONS[n]) for n in AVAILABLE_MODELS])


@router.get("/history", response_model=HistoryResponse)
def get_history(
    ticker: str = Query(..., description="Stock ticker symbol"),
    period: str = Query(DEFAULT_PERIOD, description="1d, 5d, 1mo, 3mo, 6mo, ytd, 1y, 2y, 5y, 10y, max"),
    interval: str = Query(DEFAULT_INTERVAL, description="Bar size, e.g. 5m, 15m, 1h, 1d, 1wk"),
):
    """Price history with technical indicators, straight from Yahoo Finance."""
    try:
        ticker = validate_ticker(ticker)
        data = fetch_stock_data(ticker, period, interval)
        indicators = pd.DataFrame(index=data.index)

        if interval not in INTRADAY_INTERVALS and period in WARMUP_PERIOD:
            try:
                wide = fetch_stock_data(ticker, WARMUP_PERIOD[period], interval)
                feats = compute_all_features(wide)
                indicators = feats.reindex(data.index)
            except (ValueError, ConnectionError):
                pass
        elif len(data) >= 60:
            indicators = compute_all_features(data).reindex(data.index)

        points = []
        for idx, row in data.iterrows():
            ind = indicators.loc[idx] if idx in indicators.index and len(indicators.columns) else None
            points.append(HistoryDataPoint(
                date=format_date(idx, interval),
                open=float(row["Open"]), high=float(row["High"]), low=float(row["Low"]),
                close=float(row["Close"]), volume=int(row["Volume"]),
                indicators=IndicatorData(**{k: _opt(ind[c]) for k, c in INDICATOR_COLUMNS.items() if c in ind.index})
                if ind is not None else None,
            ))
        return HistoryResponse(
            ticker=ticker, period=period, interval=interval, data=points, count=len(points),
            last_updated=market_service.utc_now_iso(),
        )
    except Exception as e:
        raise _to_http(e)


@router.get("/quote/{ticker}", response_model=Quote)
def get_quote(ticker: str):
    """Latest price, daily change, day range, market cap and 52-week range."""
    try:
        return Quote(**market_service.get_quote_detail(ticker))
    except Exception as e:
        raise _to_http(e)


@router.get("/quotes", response_model=QuotesResponse)
def get_quotes(tickers: str = Query(..., description="Comma-separated symbols, max 50")):
    symbols = [t for t in (s.strip() for s in tickers.split(",")) if t][:50]
    if not symbols:
        raise HTTPException(status_code=400, detail="Provide at least one ticker")
    quotes, errors = market_service.get_quotes(symbols)
    return QuotesResponse(quotes=[Quote(**q) for q in quotes], errors=errors)


@router.get("/search", response_model=SearchResponse)
def search(q: str = Query(..., min_length=1, max_length=50)):
    try:
        return SearchResponse(results=market_service.search(q))
    except Exception as e:
        raise _to_http(e)


@router.get("/market/overview", response_model=MarketOverviewResponse)
def market_overview():
    return MarketOverviewResponse(**market_service.market_overview())


@router.get("/predict", response_model=PredictResponse)
def get_prediction(
    ticker: str = Query(..., description="Stock ticker symbol"),
    horizon: int = Query(DEFAULT_HORIZON, ge=1, le=30, description="Prediction horizon in trading days (1-30)"),
    model: str = Query(DEFAULT_MODEL, description="Model name"),
):
    """
    Train on recent daily history and forecast the next `horizon` trading days.

    Educational only: these forecasts are unreliable and are not financial advice.
    """
    try:
        ticker = validate_ticker(ticker)
        if model not in AVAILABLE_MODELS:
            raise HTTPException(status_code=400, detail=f"Invalid model. Available models: {', '.join(AVAILABLE_MODELS)}")
        data = fetch_stock_data(ticker, settings.training_period, "1d", min_rows=settings.min_history)
        result = predict(ticker, model, horizon, data)
        r4 = lambda m: {"mae": round(m["mae"], 5), "rmse": round(m["rmse"], 5), "mape": round(m["mape"], 3),
                        "directional_accuracy": round(m["directional_accuracy"], 2)}
        return PredictResponse(
            ticker=ticker,
            model=model,
            horizon=horizon,
            training_date_range=result["training_date_range"],
            training_samples=result["training_samples"],
            last_close=result["last_close"],
            last_date=result["last_date"],
            expected_return=result["expected_return"],
            signal=result["signal"],
            confidence_level=result["confidence_level"],
            historical_data=[
                OHLCVData(date=format_date(idx, "1d"), open=float(r["Open"]), high=float(r["High"]),
                          low=float(r["Low"]), close=float(r["Close"]), volume=int(r["Volume"]))
                for idx, r in result["historical_data"].iterrows()
            ],
            predictions=[
                PredictionDataPoint(date=p["date"], predicted_price=p["predicted_price"],
                                    lower_bound=p["lower_bound"], upper_bound=p["upper_bound"])
                for _, p in result["predictions"].iterrows()
            ],
            metrics=ModelMetrics(**r4(result["metrics"])),
            baseline_metrics=BaselineMetrics(**r4(result["baseline_metrics"])),
            beats_baseline=result["beats_baseline"],
        )
    except Exception as e:
        raise _to_http(e)


# ---------------------------------------------------------------- daily AI predictions
@router.get("/predictions/daily", response_model=DailyPredictionsResponse)
def daily():
    return DailyPredictionsResponse(**daily_predictions.get_latest_predictions())


@router.get("/predictions/track-record", response_model=TrackRecordResponse)
def track_record():
    return TrackRecordResponse(**daily_predictions.get_track_record())


@router.get("/predictions/ticker/{ticker}", response_model=list[DailyPrediction])
def predictions_for_ticker(ticker: str):
    try:
        return [DailyPrediction(**r) for r in daily_predictions.get_predictions_for(validate_ticker(ticker))]
    except Exception as e:
        raise _to_http(e)


@router.post("/predictions/refresh", status_code=202)
def refresh_predictions(user: dict = Depends(get_current_user)):
    """Start a daily-prediction run in the background if today's run is missing."""
    import threading

    if daily_predictions.status["running"]:
        return {"started": False, "reason": "A run is already in progress"}
    if daily_predictions.is_up_to_date():
        return {"started": False, "reason": "Predictions are already up to date for the latest session"}
    threading.Thread(target=daily_predictions.run_daily_predictions, daemon=True).start()
    return {"started": True}


# ---------------------------------------------------------------- watchlist
@router.get("/watchlist", response_model=WatchlistResponse)
def get_watchlist(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = conn.execute("SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY added_at", (user["id"],)).fetchall()
    return WatchlistResponse(tickers=[r["ticker"] for r in rows])


@router.post("/watchlist", response_model=WatchlistResponse, status_code=201)
def add_to_watchlist(body: WatchlistRequest, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM watchlist WHERE user_id = ?", (user["id"],)).fetchone()["n"]
        if count >= 50:
            raise HTTPException(status_code=400, detail="Watchlists are limited to 50 symbols.")
        conn.execute("INSERT OR IGNORE INTO watchlist (user_id, ticker) VALUES (?, ?)", (user["id"], body.ticker))
    return get_watchlist(user)


@router.delete("/watchlist/{ticker}", response_model=WatchlistResponse)
def remove_from_watchlist(ticker: str, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute("DELETE FROM watchlist WHERE user_id = ? AND ticker = ?", (user["id"], ticker.upper()))
    return get_watchlist(user)
