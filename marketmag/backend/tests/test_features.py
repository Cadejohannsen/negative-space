import pytest
import pandas as pd
import numpy as np
from app.services.features import (
    calculate_rsi, calculate_macd, calculate_sma, calculate_ema,
    calculate_bollinger_bands, calculate_volatility
)


def test_rsi_calculation():
    """Test RSI calculation against known values."""
    # Create simple price data
    prices = pd.Series([44, 44.34, 44.09, 43.61, 44.33, 44.83, 45.10, 45.42,
                        45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28, 46.00,
                        46.03, 46.41, 46.22, 45.64])

    df = pd.DataFrame({'Close': prices})
    df = calculate_rsi(df, period=14)

    # RSI should be between 0 and 100
    assert df['rsi'].dropna().between(0, 100).all()

    # RSI should have NaN values for the first 14 rows
    assert df['rsi'].iloc[:14].isna().all()

    # RSI should have values after 14 rows
    assert df['rsi'].iloc[14:].notna().all()


def test_macd_calculation():
    """Test MACD calculation."""
    # Create price data
    prices = pd.Series([100, 101, 102, 103, 104, 105, 106, 107, 108, 109,
                        110, 111, 112, 113, 114, 115, 116, 117, 118, 119,
                        120, 121, 122, 123, 124, 125, 126, 127, 128, 129])

    df = pd.DataFrame({'Close': prices})
    df = calculate_macd(df, fast=12, slow=26, signal=9)

    # MACD columns should exist
    assert 'macd_line' in df.columns
    assert 'macd_signal' in df.columns
    assert 'macd_histogram' in df.columns

    # Histogram should equal macd_line - macd_signal
    hist_calculated = df['macd_line'] - df['macd_signal']
    np.testing.assert_array_almost_equal(
        df['macd_histogram'].fillna(0),
        hist_calculated.fillna(0),
        decimal=10
    )


def test_sma_calculation():
    """Test SMA calculation."""
    prices = pd.Series([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])

    df = pd.DataFrame({'Close': prices})
    df = calculate_sma(df, periods=[5])

    # SMA of 5 should be NaN for first 4 rows
    assert df['sma_5'].iloc[:4].isna().all()

    # SMA at index 4 should be (10+20+30+40+50)/5 = 30
    assert abs(df['sma_5'].iloc[4] - 30) < 0.01

    # SMA at index 9 should be (60+70+80+90+100)/5 = 80
    assert abs(df['sma_5'].iloc[9] - 80) < 0.01


def test_ema_calculation():
    """Test EMA calculation."""
    prices = pd.Series([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])

    df = pd.DataFrame({'Close': prices})
    df = calculate_ema(df, periods=[5])

    # EMA should not have NaN after first value
    assert df['ema_5'].iloc[1:].notna().all()

    # EMA should be close to prices for trending data
    # EMA should be less than last price for upward trend
    assert df['ema_5'].iloc[-1] < df['Close'].iloc[-1]


def test_bollinger_bands():
    """Test Bollinger Bands calculation."""
    np.random.seed(42)
    prices = pd.Series(np.random.randn(100).cumsum() + 100)

    df = pd.DataFrame({'Close': prices})
    df = calculate_bollinger_bands(df, period=20, std_dev=2)

    # Check that columns exist
    assert 'bollinger_upper' in df.columns
    assert 'bollinger_middle' in df.columns
    assert 'bollinger_lower' in df.columns

    # Check that upper > middle > lower (where not NaN)
    valid_rows = df.dropna(subset=['bollinger_upper', 'bollinger_middle', 'bollinger_lower'])
    assert (valid_rows['bollinger_upper'] > valid_rows['bollinger_middle']).all()
    assert (valid_rows['bollinger_middle'] > valid_rows['bollinger_lower']).all()

    # Check that middle equals SMA
    expected_middle = df['Close'].rolling(20).mean().loc[valid_rows.index]
    np.testing.assert_allclose(valid_rows['bollinger_middle'], expected_middle)


def test_volatility_calculation():
    """Test volatility calculation."""
    np.random.seed(42)
    prices = pd.Series(np.random.randn(100).cumsum() + 100)

    df = pd.DataFrame({'Close': prices})
    df = calculate_volatility(df, periods=[10, 20])

    # Check that columns exist
    assert 'volatility_10' in df.columns
    assert 'volatility_20' in df.columns

    # Volatility should be non-negative
    assert (df['volatility_10'].dropna() >= 0).all()
    assert (df['volatility_20'].dropna() >= 0).all()

    # Volatility should have NaN for initial rows
    assert df['volatility_10'].iloc[:9].isna().all()
    assert df['volatility_20'].iloc[:19].isna().all()


def test_features_no_inf_values():
    """Test that features don't produce infinite values."""
    np.random.seed(42)
    prices = pd.Series(np.random.randn(200).cumsum() + 100)

    df = pd.DataFrame({
        'Close': prices,
        'Open': prices + np.random.randn(200) * 0.5,
        'High': prices + np.random.randn(200) * 0.5,
        'Low': prices + np.random.randn(200) * 0.5,
        'Volume': np.random.randint(1000000, 10000000, 200)
    })

    from app.services.features import compute_all_features
    df = compute_all_features(df)

    # Check for infinite values
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        assert not np.isinf(df[col]).any(), f"Column {col} contains infinite values"
