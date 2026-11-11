import re
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

TICKER_RE = re.compile(r"^[A-Z0-9.\-=^]{1,12}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


# ---------------------------------------------------------------- market data
class OHLCVData(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class IndicatorData(BaseModel):
    sma_10: Optional[float] = None
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    ema_12: Optional[float] = None
    ema_26: Optional[float] = None
    rsi_14: Optional[float] = None
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_lower: Optional[float] = None
    bollinger_middle: Optional[float] = None
    volatility_10: Optional[float] = None
    volatility_20: Optional[float] = None


class HistoryDataPoint(OHLCVData):
    indicators: Optional[IndicatorData] = None


class HistoryResponse(BaseModel):
    ticker: str
    period: str
    interval: str
    data: List[HistoryDataPoint]
    count: int
    last_updated: str


class Quote(BaseModel):
    ticker: str
    name: Optional[str] = None
    price: float
    previous_close: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    open: Optional[float] = None
    day_high: Optional[float] = None
    day_low: Optional[float] = None
    volume: Optional[int] = None
    market_cap: Optional[float] = None
    year_high: Optional[float] = None
    year_low: Optional[float] = None
    currency: Optional[str] = None
    exchange: Optional[str] = None
    as_of: str
    sparkline: List[float] = []


class QuotesResponse(BaseModel):
    quotes: List[Quote]
    errors: Dict[str, str] = {}


class SearchResult(BaseModel):
    symbol: str
    name: str
    exchange: Optional[str] = None
    type: Optional[str] = None


class SearchResponse(BaseModel):
    results: List[SearchResult]


class MarketStatus(BaseModel):
    is_open: bool
    label: str
    now_et: str


class MarketOverviewResponse(BaseModel):
    status: MarketStatus
    indices: List[Quote]


# ---------------------------------------------------------------- predictions
class ModelMetrics(BaseModel):
    mae: float
    rmse: float
    mape: float
    directional_accuracy: float


class BaselineMetrics(ModelMetrics):
    pass


class PredictionDataPoint(BaseModel):
    date: str
    predicted_price: float
    lower_bound: float
    upper_bound: float


class PredictResponse(BaseModel):
    ticker: str
    model: str
    horizon: int
    training_date_range: str
    training_samples: int
    last_close: float
    last_date: str
    expected_return: float
    signal: Literal["Bullish", "Bearish", "Neutral"]
    confidence_level: float
    historical_data: List[OHLCVData]
    predictions: List[PredictionDataPoint]
    metrics: ModelMetrics
    baseline_metrics: BaselineMetrics
    beats_baseline: bool
    disclaimer: str = (
        "For educational purposes only. Not financial advice. Predictions are unreliable "
        "and past performance does not indicate future results."
    )


class ModelInfo(BaseModel):
    name: str
    description: str


class ModelsResponse(BaseModel):
    models: List[ModelInfo]


class DailyPrediction(BaseModel):
    ticker: str
    as_of_date: str
    model: str
    last_close: float
    pred_1d: float
    pred_5d: float
    lower_5d: float
    upper_5d: float
    expected_return_1d: float
    expected_return_5d: float
    signal: str
    backtest_dir_accuracy: float
    beats_baseline: bool
    actual_1d: Optional[float] = None
    actual_5d: Optional[float] = None
    prob_up_1d: Optional[float] = None  # calibrated chance of closing higher (pooled model only)
    prob_up_5d: Optional[float] = None


class DailyPredictionsResponse(BaseModel):
    as_of_date: Optional[str]
    generated_at: Optional[str]
    running: bool
    predictions: List[DailyPrediction]


class ModelStats(BaseModel):
    evaluated_1d: int
    hit_rate_1d: Optional[float]
    always_up_1d: Optional[float] = None  # baseline: share of the same forecasts where the price rose
    evaluated_5d: int
    hit_rate_5d: Optional[float]
    always_up_5d: Optional[float] = None
    within_band_5d: Optional[float]
    signal_calls_5d: int = 0  # Bullish/Bearish calls only
    signal_hit_rate_5d: Optional[float] = None


class EarlierModelStats(ModelStats):
    model: str
    first_date: str
    last_date: str


class TrackRecordResponse(ModelStats):
    model: str
    backtest: Optional[dict] = None  # validation-year summary of the current model
    earlier_models: List[EarlierModelStats] = []
    recent: List[DailyPrediction]


# ---------------------------------------------------------------- auth
def _clean_email(v: str) -> str:
    v = v.strip().lower()
    if not EMAIL_RE.match(v):
        raise ValueError("Enter a valid email address")
    return v


class RegisterRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=50)
    preferences: Optional["Preferences"] = None  # appearance chosen before signing up

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _clean_email(v)

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Display name cannot be blank")
        return v


class LoginRequest(BaseModel):
    email: str = Field(..., max_length=254)
    password: str = Field(..., max_length=128)


class UpdateProfileRequest(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=50)
    email: Optional[str] = Field(None, max_length=254)
    current_password: Optional[str] = Field(None, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _clean_email(v)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., max_length=128)


class UserOut(BaseModel):
    id: int
    email: str
    display_name: str
    created_at: str


# ---------------------------------------------------------------- preferences
WidgetId = Literal["market", "watchlist", "picks", "quickPredict"]
ALL_WIDGETS: tuple = ("market", "picks", "watchlist", "quickPredict")


class DashboardWidget(BaseModel):
    id: WidgetId
    visible: bool = True


class IndicatorDefaults(BaseModel):
    sma: bool = False
    ema: bool = False
    bollinger: bool = False
    volume: bool = True


def _default_widgets() -> List[DashboardWidget]:
    return [DashboardWidget(id=w) for w in ALL_WIDGETS]


class Preferences(BaseModel):
    """Everything a user can customise about how MarketMag looks and behaves."""

    model_config = ConfigDict(extra="ignore")

    theme: Literal["dark", "light", "system"] = "dark"
    accent: str = "#c4622d"
    font: Literal["poppins", "inter", "system", "mono"] = "poppins"
    density: Literal["comfortable", "compact"] = "comfortable"
    radius: Literal["sharp", "rounded", "round"] = "rounded"
    background: Literal["space", "gradient", "solid"] = "space"
    animations: bool = True
    chart_type: Literal["line", "area"] = "area"
    color_scheme: Literal["green-red", "blue-orange", "mono"] = "green-red"
    indicators: IndicatorDefaults = Field(default_factory=IndicatorDefaults)
    default_range: Literal["1d", "5d", "1mo", "6mo", "ytd", "1y", "5y"] = "6mo"
    default_model: Literal["ridge", "random_forest", "gradient_boosting", "ensemble"] = "random_forest"
    default_horizon: int = Field(7, ge=1, le=30)
    refresh_seconds: Literal[0, 30, 60, 300] = 60
    dashboard_widgets: List[DashboardWidget] = Field(default_factory=_default_widgets)

    @field_validator("accent")
    @classmethod
    def check_accent(cls, v: str) -> str:
        if not HEX_COLOR_RE.match(v):
            raise ValueError("Accent must be a hex color like #c4622d")
        return v.lower()

    @field_validator("dashboard_widgets")
    @classmethod
    def complete_widgets(cls, v: List[DashboardWidget]) -> List[DashboardWidget]:
        """Drop duplicates and append any widget the list is missing."""
        seen, out = set(), []
        for w in v:
            if w.id not in seen:
                seen.add(w.id)
                out.append(w)
        out.extend(w for w in _default_widgets() if w.id not in seen)
        return out


RegisterRequest.model_rebuild()


class WatchlistRequest(BaseModel):
    ticker: str

    @field_validator("ticker")
    @classmethod
    def check_ticker(cls, v: str) -> str:
        v = v.strip().upper()
        if not TICKER_RE.match(v):
            raise ValueError("Ticker must be 1-12 letters, numbers, dots, dashes, = or ^")
        return v


class WatchlistResponse(BaseModel):
    tickers: List[str]


# ---------------------------------------------------------------- misc
class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
