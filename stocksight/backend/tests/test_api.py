import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

from app.main import app


client = TestClient(app)


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_models():
    """Test get models endpoint."""
    response = client.get("/api/models")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) > 0
    model_names = [m["name"] for m in data["models"]]
    assert "ridge" in model_names
    assert "random_forest" in model_names
    assert "gradient_boosting" in model_names


def test_history_invalid_ticker():
    """Test history endpoint with invalid ticker."""
    response = client.get("/api/history?ticker=INVALID@#$")
    assert response.status_code == 400
    assert "error" in response.json() or "detail" in response.json()


def test_history_empty_ticker():
    """Test history endpoint with empty ticker."""
    response = client.get("/api/history?ticker=")
    assert response.status_code == 400


def test_predict_invalid_ticker():
    """Test predict endpoint with invalid ticker."""
    response = client.get("/api/predict?ticker=INVALID@#$")
    assert response.status_code == 400


def test_predict_invalid_model():
    """Test predict endpoint with invalid model."""
    response = client.get("/api/predict?ticker=AAPL&model=invalid_model")
    assert response.status_code == 400


def test_predict_invalid_horizon():
    """Test predict endpoint with invalid horizon."""
    response = client.get("/api/predict?ticker=AAPL&horizon=100")
    assert response.status_code == 422  # Validation error


def test_predict_zero_horizon():
    """Test predict endpoint with zero horizon."""
    response = client.get("/api/predict?ticker=AAPL&horizon=0")
    assert response.status_code == 422


@patch('app.services.data_service.yf.download')
def test_history_valid_ticker_mocked(mock_download):
    """Test history endpoint with valid ticker (mocked)."""
    # Create mock data
    dates = pd.date_range(start='2023-01-01', periods=250, freq='D')
    mock_data = pd.DataFrame({
        'Open': np.random.randn(250).cumsum() + 100,
        'High': np.random.randn(250).cumsum() + 102,
        'Low': np.random.randn(250).cumsum() + 98,
        'Close': np.random.randn(250).cumsum() + 100,
        'Volume': np.random.randint(1000000, 10000000, 250)
    }, index=dates)

    mock_download.return_value = mock_data

    response = client.get("/api/history?ticker=AAPL")
    assert response.status_code == 200
    data = response.json()
    assert data["ticker"] == "AAPL"
    assert "data" in data
    assert len(data["data"]) > 0
    assert "date" in data["data"][0]
    assert "open" in data["data"][0]
    assert "high" in data["data"][0]
    assert "low" in data["data"][0]
    assert "close" in data["data"][0]
    assert "volume" in data["data"][0]
    assert "indicators" in data["data"][0]


@patch('app.services.data_service.yf.download')
def test_predict_valid_ticker_mocked(mock_download):
    """Test predict endpoint with valid ticker (mocked)."""
    # Create mock data
    dates = pd.date_range(start='2022-01-01', periods=500, freq='D')
    mock_data = pd.DataFrame({
        'Open': np.random.randn(500).cumsum() + 100,
        'High': np.random.randn(500).cumsum() + 102,
        'Low': np.random.randn(500).cumsum() + 98,
        'Close': np.random.randn(500).cumsum() + 100,
        'Volume': np.random.randint(1000000, 10000000, 500)
    }, index=dates)

    mock_download.return_value = mock_data

    response = client.get("/api/predict?ticker=AAPL&horizon=7&model=ridge")
    assert response.status_code == 200
    data = response.json()
    assert data["ticker"] == "AAPL"
    assert data["model"] == "ridge"
    assert data["horizon"] == 7
    assert "historical_data" in data
    assert "predictions" in data
    assert len(data["predictions"]) == 7
    assert "metrics" in data
    assert "baseline_metrics" in data
    assert "beats_baseline" in data
    assert "disclaimer" in data


@patch('app.services.data_service.yf.download')
def test_history_short_range(mock_download):
    """History endpoint returns short ranges such as one quarter of data."""
    # Create mock data with less than 200 rows
    dates = pd.date_range(start='2023-01-01', periods=50, freq='D')
    mock_data = pd.DataFrame({
        'Open': np.random.randn(50).cumsum() + 100,
        'High': np.random.randn(50).cumsum() + 102,
        'Low': np.random.randn(50).cumsum() + 98,
        'Close': np.random.randn(50).cumsum() + 100,
        'Volume': np.random.randint(1000000, 10000000, 50)
    }, index=dates)

    mock_download.return_value = mock_data

    response = client.get("/api/history?ticker=AAPL&period=3mo")
    # Short ranges are valid for charting; only model training needs long history
    assert response.status_code == 200
    assert response.json()["count"] == 50


@patch('app.services.data_service.yf.download')
def test_predict_insufficient_data(mock_download):
    """Test predict endpoint with insufficient data."""
    # Create mock data with less than 200 rows
    dates = pd.date_range(start='2023-01-01', periods=50, freq='D')
    mock_data = pd.DataFrame({
        'Open': np.random.randn(50).cumsum() + 100,
        'High': np.random.randn(50).cumsum() + 102,
        'Low': np.random.randn(50).cumsum() + 98,
        'Close': np.random.randn(50).cumsum() + 100,
        'Volume': np.random.randint(1000000, 10000000, 50)
    }, index=dates)

    mock_download.return_value = mock_data

    response = client.get("/api/predict?ticker=AAPL")
    # Training needs at least MIN_HISTORY rows, so this is a client error
    assert response.status_code == 400
    assert "Insufficient" in response.json()["detail"]


@patch('app.services.data_service.yf.download')
def test_ticker_validation_case_insensitive(mock_download):
    """Lowercase tickers are accepted and normalised to uppercase."""
    dates = pd.date_range(start='2023-01-01', periods=250, freq='B')
    mock_download.return_value = pd.DataFrame({
        'Open': 100.0, 'High': 101.0, 'Low': 99.0,
        'Close': np.linspace(100, 120, 250), 'Volume': 1_000_000,
    }, index=dates)
    response = client.get("/api/history?ticker=aapl")
    assert response.status_code == 200
    assert response.json()["ticker"] == "AAPL"


def test_predict_response_schema():
    """Test that predict response matches expected schema."""
    # This is a schema validation test
    # We'll verify the response has all required fields
    with patch('app.services.data_service.yf.download') as mock_download:
        dates = pd.date_range(start='2022-01-01', periods=500, freq='D')
        mock_data = pd.DataFrame({
            'Open': np.random.randn(500).cumsum() + 100,
            'High': np.random.randn(500).cumsum() + 102,
            'Low': np.random.randn(500).cumsum() + 98,
            'Close': np.random.randn(500).cumsum() + 100,
            'Volume': np.random.randint(1000000, 10000000, 500)
        }, index=dates)
        mock_download.return_value = mock_data

        response = client.get("/api/predict?ticker=AAPL&horizon=7")
        assert response.status_code == 200
        data = response.json()

        # Check required fields
        required_fields = [
            'ticker', 'model', 'horizon', 'training_date_range',
            'training_samples', 'historical_data', 'predictions',
            'metrics', 'baseline_metrics', 'beats_baseline', 'disclaimer'
        ]
        for field in required_fields:
            assert field in data, f"Missing field: {field}"

        # Check metrics structure
        assert 'mae' in data['metrics']
        assert 'rmse' in data['metrics']
        assert 'mape' in data['metrics']
        assert 'directional_accuracy' in data['metrics']

        # Check baseline metrics structure
        assert 'mae' in data['baseline_metrics']
        assert 'rmse' in data['baseline_metrics']
        assert 'mape' in data['baseline_metrics']
        assert 'directional_accuracy' in data['baseline_metrics']

        # Check predictions structure
        assert len(data['predictions']) > 0
        assert 'date' in data['predictions'][0]
        assert 'predicted_price' in data['predictions'][0]
        assert 'lower_bound' in data['predictions'][0]
        assert 'upper_bound' in data['predictions'][0]
        for p in data['predictions']:
            assert p['lower_bound'] <= p['predicted_price'] <= p['upper_bound']
        assert data['predictions'][0]['date'] > data['historical_data'][-1]['date']
        assert data['signal'] in ('Bullish', 'Bearish', 'Neutral')

        # Check historical data structure
        assert len(data['historical_data']) > 0
        assert 'date' in data['historical_data'][0]
        assert 'open' in data['historical_data'][0]
        assert 'high' in data['historical_data'][0]
        assert 'low' in data['historical_data'][0]
        assert 'close' in data['historical_data'][0]
        assert 'volume' in data['historical_data'][0]
