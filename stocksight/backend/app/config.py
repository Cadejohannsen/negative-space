from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(env_file=str(BACKEND_DIR / ".env"), extra="ignore")

    # Data / model
    cache_ttl: int = 900  # seconds that daily price history is cached
    quote_cache_ttl: int = 60  # seconds that live quotes are cached
    min_history: int = 200  # minimum daily rows needed to train a model
    max_horizon: int = 30  # maximum prediction horizon in trading days
    training_period: str = "2y"  # how much daily history the models train on

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:5173"
    enable_lstm: bool = False

    # Auth
    database_path: str = str(BACKEND_DIR / "data" / "marketmag.db")
    session_days: int = 30
    cookie_secure: bool = False  # set true when served over HTTPS

    # Daily AI predictions
    enable_scheduler: bool = True
    scheduler_check_minutes: int = 30
    daily_model: str = "pooled_gbm"  # see services/pooled_model.py
    daily_training_period: str = "10y"  # history the daily model learns from
    max_watchlist_tickers_in_daily_run: int = 40

    # News sentiment (off until it is shown to help; see docs/NEWS_SENTIMENT.md)
    use_news_features: bool = False
    news_history_start: str = "2017-01-01"  # GDELT's searchable history begins here
    news_request_spacing: float = 6.0  # seconds between GDELT requests (their limit is 1 per 5 s)
    news_max_retries: int = 6


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


AVAILABLE_MODELS = ["ridge", "random_forest", "gradient_boosting", "ensemble"]
MODEL_DESCRIPTIONS = {
    "ridge": "Ridge regression - Linear model with L2 regularization",
    "random_forest": "Random Forest - Ensemble of decision trees",
    "gradient_boosting": "Gradient Boosting - Sequential ensemble method",
    "ensemble": "Ensemble - Average of Ridge, Random Forest and Gradient Boosting",
}

DEFAULT_MODEL = "random_forest"
DEFAULT_HORIZON = 7
DEFAULT_PERIOD = "1y"
DEFAULT_INTERVAL = "1d"

# Tickers the AI forecasts every trading day, shown on the Predictions page.
DAILY_UNIVERSE = [
    "SPY", "QQQ", "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO",
    "BRK-B", "JPM", "V", "MA", "UNH", "XOM", "JNJ", "WMT", "PG", "HD",
    "COST", "NFLX", "AMD", "DIS", "BAC", "KO", "PEP", "CRM", "ORCL", "ADBE",
    "BA",
]

# Indices shown in the market overview strip.
MARKET_INDICES = {
    "^GSPC": "S&P 500",
    "^DJI": "Dow Jones",
    "^IXIC": "Nasdaq",
    "^RUT": "Russell 2000",
    "^VIX": "VIX",
}
