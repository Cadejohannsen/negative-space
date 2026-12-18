import pandas as pd
import numpy as np
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def calculate_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate daily percent change and log returns.

    Args:
        df: DataFrame with 'Close' column

    Returns:
        DataFrame with added 'return' and 'log_return' columns
    """
    df = df.copy()
    df['return'] = df['Close'].pct_change()
    df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))
    return df


def calculate_sma(df: pd.DataFrame, periods: list = [10, 20, 50]) -> pd.DataFrame:
    """
    Calculate Simple Moving Averages.

    Args:
        df: DataFrame with 'Close' column
        periods: List of periods for SMA

    Returns:
        DataFrame with added SMA columns
    """
    df = df.copy()
    for period in periods:
        df[f'sma_{period}'] = df['Close'].rolling(window=period).mean()
    return df


def calculate_ema(df: pd.DataFrame, periods: list = [12, 26]) -> pd.DataFrame:
    """
    Calculate Exponential Moving Averages.

    Args:
        df: DataFrame with 'Close' column
        periods: List of periods for EMA

    Returns:
        DataFrame with added EMA columns
    """
    df = df.copy()
    for period in periods:
        df[f'ema_{period}'] = df['Close'].ewm(span=period, adjust=False).mean()
    return df


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Calculate Relative Strength Index (RSI).

    Uses the standard 14-period calculation with wilder's smoothing.

    Args:
        df: DataFrame with 'Close' column
        period: RSI period (default 14)

    Returns:
        DataFrame with added 'rsi' column
    """
    df = df.copy()

    # Calculate price changes
    delta = df['Close'].diff()

    # Separate gains and losses (clip keeps the leading NaN so the warm-up is exactly `period` rows)
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    # Wilder's smoothing is an exponential average with alpha = 1 / period
    gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

    # Calculate RS and RSI
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))

    return df


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """
    Calculate MACD (Moving Average Convergence Divergence).

    Args:
        df: DataFrame with 'Close' column
        fast: Fast EMA period (default 12)
        slow: Slow EMA period (default 26)
        signal: Signal line EMA period (default 9)

    Returns:
        DataFrame with added macd_line, macd_signal, macd_histogram columns
    """
    df = df.copy()

    # Calculate EMAs
    ema_fast = df['Close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['Close'].ewm(span=slow, adjust=False).mean()

    # MACD line
    df['macd_line'] = ema_fast - ema_slow

    # Signal line
    df['macd_signal'] = df['macd_line'].ewm(span=signal, adjust=False).mean()

    # Histogram
    df['macd_histogram'] = df['macd_line'] - df['macd_signal']

    return df


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.DataFrame:
    """
    Calculate Bollinger Bands.

    Args:
        df: DataFrame with 'Close' column
        period: Period for middle band (default 20)
        std_dev: Standard deviations for bands (default 2)

    Returns:
        DataFrame with added bollinger_upper, bollinger_middle, bollinger_lower columns
    """
    df = df.copy()

    # Middle band (SMA)
    df['bollinger_middle'] = df['Close'].rolling(window=period).mean()

    # Standard deviation
    rolling_std = df['Close'].rolling(window=period).std()

    # Upper and lower bands
    df['bollinger_upper'] = df['bollinger_middle'] + (rolling_std * std_dev)
    df['bollinger_lower'] = df['bollinger_middle'] - (rolling_std * std_dev)

    return df


def calculate_volatility(df: pd.DataFrame, periods: list = [10, 20]) -> pd.DataFrame:
    """
    Calculate rolling volatility (standard deviation of returns).

    Args:
        df: DataFrame with 'Close' column
        periods: List of periods for volatility calculation

    Returns:
        DataFrame with added volatility columns
    """
    df = df.copy()

    # Calculate returns first
    df['return'] = df['Close'].pct_change()

    for period in periods:
        df[f'volatility_{period}'] = df['return'].rolling(window=period).std()

    return df


def calculate_volume_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate volume-related features.

    Args:
        df: DataFrame with 'Volume' column

    Returns:
        DataFrame with added volume change and volume MA columns
    """
    df = df.copy()

    # Volume change
    df['volume_change'] = df['Volume'].pct_change().replace([np.inf, -np.inf], 0.0)

    # Volume moving average
    df['volume_ma'] = df['Volume'].rolling(window=20).mean()

    return df


def calculate_lag_features(df: pd.DataFrame, lag_periods: list = [1, 2, 3, 5, 10]) -> pd.DataFrame:
    """
    Calculate lag features for close prices and returns.

    IMPORTANT: This shifts data BACKWARD to avoid data leakage.
    For example, lag_1_close is yesterday's close, not tomorrow's.

    Args:
        df: DataFrame with 'Close' column
        lag_periods: List of lag periods

    Returns:
        DataFrame with added lag columns
    """
    df = df.copy()

    # Calculate returns first if not already present
    if 'return' not in df.columns:
        df['return'] = df['Close'].pct_change()

    # Lag features for close prices
    for period in lag_periods:
        df[f'lag_{period}_close'] = df['Close'].shift(period)

    # Lag features for returns
    for period in lag_periods:
        df[f'lag_{period}_return'] = df['return'].shift(period)

    return df


def compute_all_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all technical indicators and features.

    This function:
    1. Calculates returns, moving averages, RSI, MACD, Bollinger Bands
    2. Calculates volatility and volume features
    3. Adds lag features (shifted backward to avoid data leakage)
    4. Drops rows with NaN values

    Args:
        df: DataFrame with OHLCV columns

    Returns:
        DataFrame with all features computed and NaN rows dropped
    """
    df = df.copy()

    # Calculate all features
    df = calculate_returns(df)
    df = calculate_sma(df)
    df = calculate_ema(df)
    df = calculate_rsi(df)
    df = calculate_macd(df)
    df = calculate_bollinger_bands(df)
    df = calculate_volatility(df)
    df = calculate_volume_features(df)
    df = calculate_lag_features(df)

    # Drop rows with NaN values (from rolling calculations and lags)
    df = df.replace([np.inf, -np.inf], np.nan).dropna()

    logger.debug("Computed features for %d rows (after dropping NaN)", len(df))

    return df


def get_feature_columns() -> list:
    """
    Get list of feature column names used for modeling.

    Returns:
        List of feature column names
    """
    return [
        'return',
        'log_return',
        'sma_10', 'sma_20', 'sma_50',
        'ema_12', 'ema_26',
        'rsi',
        'macd_line', 'macd_signal', 'macd_histogram',
        'bollinger_upper', 'bollinger_middle', 'bollinger_lower',
        'volatility_10', 'volatility_20',
        'volume_change', 'volume_ma',
        'lag_1_close', 'lag_2_close', 'lag_3_close', 'lag_5_close', 'lag_10_close',
        'lag_1_return', 'lag_2_return', 'lag_3_return', 'lag_5_return', 'lag_10_return',
    ]


def prepare_features_for_modeling(df: pd.DataFrame) -> tuple:
    """
    Prepare features and target for modeling.

    Target is next-day return (shifted -1, i.e., tomorrow's return).

    Args:
        df: DataFrame with OHLCV data

    Returns:
        Tuple of (features DataFrame, target Series)
    """
    # Compute all features
    df = compute_all_features(df)

    # Get feature columns
    feature_cols = get_feature_columns()

    # Ensure all feature columns exist
    missing_cols = [col for col in feature_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing feature columns: {missing_cols}")

    # Features
    X = df[feature_cols].copy()

    # Target: next-day return (shift -1 means tomorrow's return)
    # We use return.shift(-1) to get the return for the next day
    y = df['return'].shift(-1)

    # Drop the last row (which has NaN target)
    X = X[:-1]
    y = y[:-1]

    return X, y


def build_dataset(df: pd.DataFrame) -> dict:
    """
    Everything the model needs from one price history.

    Returns a dict with:
      X / y      - training rows (features at day t, return from t to t+1)
      close      - close price at day t for each training row
      X_latest   - features for the most recent day (no target yet), used to forecast
    """
    full = compute_all_features(df)
    feature_cols = get_feature_columns()
    missing = [c for c in feature_cols if c not in full.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    if len(full) < 2:
        raise ValueError("Not enough history to compute indicators")

    X_all = full[feature_cols]
    y_all = full['Close'].pct_change().shift(-1)
    return {
        'X': X_all.iloc[:-1],
        'y': y_all.iloc[:-1],
        'close': full['Close'].iloc[:-1],
        'X_latest': X_all.iloc[[-1]],
    }
