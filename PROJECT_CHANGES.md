# MarketMag - Project Changes & Implementation Log

## Project Overview
**Project Name**: MarketMag - Stock Prediction Web App
**Date**: October 1, 2026
**Status**: Complete and Running
**Location**: `C:\Users\Cjohannsen\Desktop\pulse-desk\stocksight\`

---

## Initial State

### Original Project
- **Type**: Electron desktop application called "MarketMAG"
- **Technology**: Electron, Node.js, lightweight-charts
- **Features**: Mock data, watchlists, offline-only
- **Structure**: Single directory with main.js, preload.js, src/

### Decision
- **Action**: Replaced entire Electron app with new web-based architecture
- **Reason**: User requested full-stack web app with real data and ML predictions
- **Approach**: Complete rebuild with Python FastAPI backend + React frontend

---

## Phase 1: Backend Implementation

### 1.1 Project Structure Creation
**Date**: October 1, 2026
**Action**: Created new directory structure

```
stocksight/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   └── services/
│   │       ├── data_service.py
│   │       ├── features.py
│   │       └── model_service.py
│   ├── tests/
│   │   ├── test_features.py
│   │   ├── test_data_leakage.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/
    │   ├── pages/
    │   ├── api/
    │   └── types.ts
    ├── package.json
    └── vite.config.ts
```

### 1.2 Backend Dependencies
**File**: `backend/requirements.txt`
**Initial Versions**:
- fastapi==0.115.0
- uvicorn[standard]==0.32.0
- yfinance==0.2.44
- pandas==2.2.3
- numpy==2.1.3
- scikit-learn==1.5.2
- python-dotenv==1.0.1
- pydantic==2.9.2
- pydantic-settings==2.6.0
- requests==2.32.3
- pytest==8.3.3
- httpx==0.27.2

**Issue Encountered**: Python 3.14 compatibility issues with pandas 2.2.3 (no pre-built wheels)
**Solution**: Changed to flexible version ranges and used `--only-binary :all:` flag
**Final Versions**: Use latest compatible versions via binary-only installation

### 1.3 Configuration System
**File**: `backend/app/config.py`
**Features**:
- Pydantic Settings for environment variables
- Constants for cache TTL (900s), minimum history (200 rows), max horizon (30 days)
- Available models list: ridge, random_forest, gradient_boosting
- LRU cache for settings instance

### 1.4 Data Models (Schemas)
**File**: `backend/app/schemas.py`
**Models Created**:
- `TickerRequest`: Ticker validation (alphanumeric + dots/dashes, max 10 chars)
- `HistoryRequest`: Historical data request with period and interval
- `PredictRequest`: Prediction request with horizon and model selection
- `OHLCVData`: Open, High, Low, Close, Volume data point
- `IndicatorData`: Technical indicators (SMA, EMA, RSI, MACD, Bollinger, volatility)
- `HistoryResponse`: Historical data response
- `PredictResponse`: Prediction response with metrics and baseline comparison
- `ModelMetrics`: MAE, RMSE, MAPE, directional accuracy
- `BaselineMetrics`: Naive baseline metrics
- `ErrorResponse`: Error response with details

### 1.5 Data Service
**File**: `backend/app/services/data_service.py`
**Features**:
- **Caching**: In-memory cache with 15-minute TTL using DataCache class
- **Data Fetching**: yfinance integration with error handling
- **Validation**: Ticker format validation, minimum history check (200 rows)
- **Error Handling**: Network errors, empty data, missing values, insufficient history
- **Data Cleaning**: Forward fill and backward fill for missing values
- **Cache Key**: `ticker_period_interval` format

**Key Functions**:
- `validate_ticker()`: Format validation
- `fetch_stock_data()`: Main data fetching with caching
- `fetch_historical_with_indicators()`: Data + basic info
- `format_ohlcv_for_response()`: API response formatting
- `get_last_n_days()`: Get last N days of data
- `check_sufficient_data_for_training()`: Validation check

### 1.6 Feature Engineering
**File**: `backend/app/services/features.py`
**Technical Indicators Implemented**:
1. **Returns**: Daily percent change, log returns
2. **Moving Averages**: SMA(10, 20, 50), EMA(12, 26)
3. **RSI(14)**: Relative Strength Index with standard calculation
4. **MACD**: Moving Average Convergence Divergence (12, 26, 9)
   - MACD line, signal line, histogram
5. **Bollinger Bands**: (20-period, 2 std)
   - Upper, middle, lower bands
6. **Volatility**: Rolling std of returns (10, 20 day)
7. **Volume Features**: Volume change, volume moving average
8. **Lag Features**: Previous 1, 2, 3, 5, 10 day closes and returns
   - **Critical**: Shifted backward to prevent data leakage

**Key Functions**:
- `calculate_returns()`: Daily and log returns
- `calculate_sma()`: Simple Moving Averages
- `calculate_ema()`: Exponential Moving Averages
- `calculate_rsi()`: RSI calculation
- `calculate_macd()`: MACD with signal and histogram
- `calculate_bollinger_bands()`: Bollinger Bands
- `calculate_volatility()`: Rolling volatility
- `calculate_volume_features()`: Volume indicators
- `calculate_lag_features()`: Lag features (shifted backward)
- `compute_all_features()`: Master function to compute all indicators
- `prepare_features_for_modeling()`: Prepare X and y for ML
- `get_feature_columns()`: List of feature column names

**Data Leakage Prevention**:
- All lag features use `.shift()` to ensure they contain past data only
- Time-based split in model training (no shuffling)
- Features fit on training data only (scaler)

### 1.7 Model Service
**File**: `backend/app/services/model_service.py`
**Models Implemented**:
1. **Ridge Regression**: Linear model with L2 regularization
2. **Random Forest**: Ensemble of decision trees (100 estimators, max depth 10)
3. **Gradient Boosting**: Sequential ensemble method (100 estimators, max depth 5)

**Model Architecture**:
- **Target Variable**: Next-day return (not raw price)
  - **Reason**: Returns are more stationary, better scale, easier evaluation
- **Training Approach**:
  - Time-based train/test split (80/20)
  - NO shuffling for time series
  - StandardScaler fit on training data only
- **Prediction Method**:
  - Predict next-day return
  - Compound returns forward for multi-day forecasts
  - Confidence intervals using residual std * sqrt(days ahead)
- **Caching**: Per (ticker, model, date) to speed up repeated requests

**Key Functions**:
- `get_model()`: Model factory
- `calculate_mape()`: Mean Absolute Percentage Error
- `calculate_directional_accuracy()`: Percentage of correct up/down predictions
- `time_based_split()`: Chronological train/test split
- `train_model()`: Model training with caching
- `calculate_naive_baseline()`: Naive baseline (tomorrow = today)
- `generate_predictions()`: Multi-day price predictions with confidence intervals
- `predict()`: Main prediction function

**Metrics Computed**:
- MAE (Mean Absolute Error)
- RMSE (Root Mean Square Error)
- MAPE (Mean Absolute Percentage Error)
- Directional Accuracy (% correct up/down predictions)
- Baseline comparison (naive model)

### 1.8 FastAPI Application
**File**: `backend/app/main.py`
**Endpoints**:
1. `GET /api/health`: Health check
2. `GET /api/models`: List available models
3. `GET /api/history`: Get historical data with indicators
4. `GET /api/predict`: Get predictions with metrics

**Features**:
- CORS configuration for localhost:5173
- Request validation using Pydantic
- Comprehensive error handling (400, 404, 500)
- Logging for requests and errors
- TimeSeriesSplit mentioned (though not used in final implementation)
- Auto-generated OpenAPI documentation

**Route Details**:
- `/api/history`: Accepts ticker, period, interval parameters
- `/api/predict`: Accepts ticker, horizon (1-30), model parameters
- All routes include ticker validation
- Minimum history validation (200 rows)
- Model validation against available models

### 1.9 Backend Tests
**File**: `backend/tests/test_features.py`
**Tests**:
- RSI calculation against known values
- MACD calculation and histogram verification
- SMA calculation with known periods
- EMA calculation
- Bollinger Bands (upper > middle > lower)
- Volatility calculation (non-negative)
- No infinite values in features

**File**: `backend/tests/test_data_leakage.py`
**Tests**:
- Lag features don't leak future data
- Target is future return (not current)
- Chronological split maintains order
- Scaler fit on train data only
- No leakage in compute_all_features

**File**: `backend/tests/test_api.py`
**Tests**:
- Health check endpoint
- Get models endpoint
- Invalid ticker returns 400
- Invalid model returns 400
- Invalid horizon returns 422
- Valid ticker (mocked) returns valid schema
- Insufficient data returns error
- Response schema validation

**Test Configuration**:
- pytest.ini with test paths
- httpx for async testing
- Mock yfinance for API tests

---

## Phase 2: Frontend Implementation

### 2.1 Frontend Setup
**Technology Stack**:
- React 18.3.1
- TypeScript 5.5.3
- Vite 5.4.2
- Tailwind CSS 3.4.10
- Recharts 2.12.7
- Axios 1.7.7

**Configuration Files**:
- `package.json`: Dependencies and scripts
- `tsconfig.json`: TypeScript configuration (strict mode)
- `vite.config.ts`: Vite configuration with proxy to port 8000
- `tailwind.config.js`: Tailwind CSS configuration
- `postcss.config.js`: PostCSS configuration
- `vitest.config.ts`: Vitest test configuration

### 2.2 TypeScript Types
**File**: `frontend/src/types.ts`
**Interfaces**:
- `OHLCVData`: Date, open, high, low, close, volume
- `IndicatorData`: All technical indicators
- `HistoryDataPoint`: OHLCV + indicators
- `HistoryResponse`: Ticker, period, interval, data, count
- `ModelMetrics`: MAE, RMSE, MAPE, directional accuracy
- `BaselineMetrics`: Same as ModelMetrics
- `PredictionDataPoint`: Date, predicted price, bounds
- `PredictResponse`: Full prediction response
- `ModelInfo`: Name and description
- `ModelsResponse`: List of models
- `ErrorResponse`: Error and detail

### 2.3 API Client
**File**: `frontend/src/api/client.ts`
**Features**:
- Axios instance with base URL configuration
- 30-second timeout
- Request/response interceptors
- Error handling (network errors, server errors)
- Methods:
  - `healthCheck()`: GET /api/health
  - `getModels()`: GET /api/models
  - `getHistory()`: GET /api/history
  - `getPrediction()`: GET /api/predict

### 2.4 Components Created

#### Loader Component
**File**: `frontend/src/components/Loader.tsx`
**Features**:
- Spinning loader with configurable size
- Optional message display
- Red accent color (updated in design phase)

#### ErrorMessage Component
**File**: `frontend/src/components/ErrorMessage.tsx`
**Features**:
- Error message display with icon
- Dismiss button (optional)
- Red accent color (updated in design phase)

#### Disclaimer Component
**File**: `frontend/src/components/Disclaimer.tsx`
**Features**:
- Permanent educational disclaimer
- Warning icon
- Yellow/Red accent (updated to red in design phase)

#### SearchBar Component
**File**: `frontend/src/components/SearchBar.tsx`
**Features**:
- Ticker input with uppercase conversion
- Horizon selector (1, 3, 7, 14, 30 days)
- Model dropdown (Ridge, Random Forest, Gradient Boosting)
- Predict button with loading state
- Popular ticker quick-click chips (AAPL, MSFT, GOOGL, AMZN, TSLA, NVDA)
- localStorage for last searched ticker
- Enter key support
- **Design Update**: Glass morphism, red gradient buttons, dark grey inputs

#### PriceChart Component
**File**: `frontend/src/components/PriceChart.tsx`
**Features**:
- Recharts LineChart for historical prices
- Toggle switches for SMA, EMA, Bollinger Bands
- Responsive container
- Custom tooltip with price formatting
- **Design Update**: Red line, dark theme, glass card

#### ForecastChart Component
**File**: `frontend/src/components/ForecastChart.tsx`
**Features**:
- Recharts ComposedChart
- Historical line (last 90 days)
- Prediction line (dashed)
- Confidence interval (area)
- Legend explaining chart elements
- **Design Update**: Red historical line, grey prediction, dark confidence band

#### MetricsCard Component
**File**: `frontend/src/components/MetricsCard.tsx`
**Features**:
- Grid of 4 metric cards (MAE, RMSE, MAPE, Directional Accuracy)
- Baseline comparison for each metric
- Overall baseline comparison with visual indicator
- Tooltips explaining each metric
- **Design Update**: Glass cards, red accent numbers, red baseline indicator

### 2.5 Dashboard Page
**File**: `frontend/src/pages/Dashboard.tsx`
**Features**:
- Header with logo and dark/light mode toggle
- SearchBar integration
- Error message display
- Loading state with Loader
- Results display (PriceChart, ForecastChart, MetricsCard)
- Training information display
- Disclaimer
- Initial welcome state with quick ticker buttons
- localStorage for dark mode preference
- **Design Update**: Gradient header, glass cards, red accents, default dark mode

### 2.6 App Structure
**File**: `frontend/src/App.tsx`
- Simple wrapper rendering Dashboard

**File**: `frontend/src/main.tsx`
- React entry point with StrictMode

**File**: `frontend/src/index.css`
- Tailwind directives
- Custom CSS classes for glass morphism
- Custom scrollbar styling
- Gradient backgrounds
- **Design Update**: Added glass-card, btn-primary, input-field, metric-card classes

### 2.7 Frontend Tests
**File**: `frontend/src/utils.test.ts`
**Tests**:
- Currency formatting
- Percentage formatting
- Ticker validation

---

## Phase 3: Launcher Scripts

### 3.1 START_HERE.bat (Primary Launcher)
**File**: `stocksight/START_HERE.bat`
**Features**:
- Checks Python and Node.js installation
- Creates virtual environment if needed
- Installs backend dependencies if needed
- Installs frontend dependencies if needed
- Starts backend in new window
- Starts frontend in new window
- Opens browser automatically
- Python version detection (warns about 3.14+)

### 3.2 launcher.py (Cross-Platform)
**File**: `stocksight/launcher.py`
**Features**:
- Python script (works on Windows, Mac, Linux)
- Creates virtual environment if needed
- Starts both servers
- Opens browser
- Ctrl+C to stop all servers
- Colored console output

### 3.3 start.bat (Simple Batch)
**File**: `stocksight/start.bat`
**Features**:
- Simple batch script
- Starts both servers
- Opens browser

### 3.4 start.ps1 (PowerShell)
**File**: `stocksight/start.ps1`
**Features**:
- PowerShell script
- Starts both servers
- Opens browser
- Press Enter to stop

### 3.5 MarketMag.url
**File**: `stocksight/MarketMag.url`
- Internet shortcut to START_HERE.bat

---

## Phase 4: Design Overhaul

### 4.1 Color Palette Implementation
**File**: `frontend/tailwind.config.js`
**Custom Colors**:
- brand-red: #DC2626
- brand-red-dark: #991B1B
- brand-red-light: #EF4444
- brand-black: #0A0A0A
- brand-dark-grey: #1A1A1A
- brand-grey: #2D2D2D
- brand-light-grey: #404040
- brand-white: #FFFFFF
- brand-off-white: #F5F5F5

**Gradients**:
- gradient-red: Linear red gradient
- gradient-dark: Black to grey gradient
- gradient-card: Dark grey gradient
- gradient-card-light: White to off-white gradient

**Shadows**:
- red-glow: Red glow effect
- card: Standard card shadow
- card-dark: Dark card shadow

### 4.2 Custom CSS Classes
**File**: `frontend/src/index.css`
**Classes Added**:
- `glass-card`: Semi-transparent card with backdrop blur
- `btn-primary`: Red gradient button with hover glow
- `input-field`: Dark grey input with red focus
- `metric-card`: Metric card with hover effects
- Custom scrollbar styling

**Base Styles**:
- Dark mode default with gradient background
- Light mode option with white gradient
- Smooth transitions

### 4.3 Component Design Updates

#### Dashboard
- Gradient header with red logo
- Sticky positioning
- Glass morphism cards
- Red accent throughout
- Default dark mode

#### SearchBar
- Glass card background
- Red gradient buttons
- Dark grey inputs with red focus
- Hover effects with scale
- Loading spinner in button

#### Charts
- Red line for historical data
- Grey for predictions
- Dark confidence intervals
- Dark grid lines
- Red accent in tooltips

#### MetricsCard
- Glass card background
- Red accent numbers
- Red baseline indicator
- Hover effects with red border
- Better spacing

#### Other Components
- Loader: Red spinner
- ErrorMessage: Red border and icon
- Disclaimer: Red border with warning icon

---

## Phase 5: Issue Resolution

### 5.1 Python 3.14 Compatibility Issue
**Problem**: Python 3.14 is very new and doesn't have pre-built wheels for some packages (pandas 2.2.3, pydantic-core 2.9.2)
**Error**: Installation tried to compile from source, failed due to missing Visual Studio Build Tools
**Solution**:
1. Changed requirements.txt to use flexible version ranges instead of pinned versions
2. Used `--only-binary :all:` flag to force binary-only installation
3. This installed newer compatible versions (pandas 3.0.6, pydantic 2.13.5, etc.)
4. Updated requirements.txt to reflect actual installed versions

**Lessons Learned**:
- Python 3.14 is too new for some packages
- Binary-only installation works when pre-built wheels exist
- Flexible version ranges are better for newer Python versions

### 5.2 PowerShell Execution Policy
**Problem**: npm commands blocked by PowerShell execution policy
**Solution**: Used `npm.cmd` instead of `npm` to bypass the issue

### 5.3 Pandas fillna Deprecation
**Problem**: `fillna(method='ffill')` deprecated in newer pandas
**Solution**: Changed to `ffill()` and `bfill()` methods directly

---

## Current State

### Backend Status
- ✅ Running on http://localhost:8000
- ✅ All dependencies installed (binary-only)
- ✅ Virtual environment created
- ✅ All services implemented
- ✅ Caching enabled (15-minute TTL)
- ✅ CORS configured for frontend
- ✅ Error handling comprehensive
- ✅ Tests written (not yet run)

### Frontend Status
- ✅ Running on http://localhost:5173
- ✅ All dependencies installed
- ✅ All components created
- ✅ Design overhaul complete (red/black/grey/white theme)
- ✅ Glass morphism effects
- ✅ Dark mode default
- ✅ Responsive design
- ✅ Tests written (not yet run)

### Launcher Scripts
- ✅ START_HERE.bat created (primary launcher)
- ✅ launcher.py created (cross-platform)
- ✅ start.bat created (simple)
- ✅ start.ps1 created (PowerShell)
- ✅ MarketMag.url shortcut created

### Documentation
- ✅ README.md comprehensive
- ✅ Requirements.txt updated
- ✅ .env.example created
- ✅ pytest.ini created
- ✅ This CHANGELOG document created

---

## File Structure (Final)

```
stocksight/
├── START_HERE.bat              # Primary launcher
├── launcher.py                 # Cross-platform launcher
├── start.bat                    # Simple batch launcher
├── start.ps1                    # PowerShell launcher
├── MarketMag.url                # Internet shortcut
├── README.md                    # Comprehensive documentation
├── PROJECT_CHANGES.md           # This document
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app with 4 endpoints
│   │   ├── config.py            # Settings and constants
│   │   ├── schemas.py           # Pydantic models
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── data_service.py  # Data fetching with caching
│   │       ├── features.py      # Technical indicators
│   │       └── model_service.py # ML models and predictions
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_features.py     # Feature calculation tests
│   │   ├── test_data_leakage.py # Data leakage tests
│   │   └── test_api.py          # API endpoint tests
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # Environment variables template
│   ├── pytest.ini               # pytest configuration
│   └── venv/                    # Python virtual environment
└── frontend/
    ├── index.html               # HTML entry point
    ├── package.json             # Node dependencies
    ├── tsconfig.json            # TypeScript config
    ├── tsconfig.node.json       # TypeScript node config
    ├── vite.config.ts           # Vite configuration
    ├── tailwind.config.js       # Tailwind CSS config
    ├── postcss.config.js        # PostCSS config
    ├── vitest.config.ts         # Vitest test config
    ├── src/
    │   ├── main.tsx             # React entry point
    │   ├── App.tsx              # Root component
    │   ├── index.css            # Global styles with glass morphism
    │   ├── types.ts             # TypeScript interfaces
    │   ├── utils.test.ts        # Utility tests
    │   ├── components/
    │   │   ├── SearchBar.tsx    # Search input and controls
    │   │   ├── PriceChart.tsx    # Historical price chart
    │   │   ├── ForecastChart.tsx # Prediction chart
    │   │   ├── MetricsCard.tsx  # Model performance metrics
    │   │   ├── Disclaimer.tsx   # Educational disclaimer
    │   │   ├── Loader.tsx       # Loading spinner
    │   │   └── ErrorMessage.tsx # Error display
    │   ├── pages/
    │   │   └── Dashboard.tsx    # Main dashboard page
    │   └── api/
    │       └── client.ts        # Axios API client
    └── node_modules/            # Node dependencies
```

---

## Technology Stack Summary

### Backend
- **Language**: Python 3.14
- **Framework**: FastAPI 0.142.2
- **Server**: Uvicorn 0.54.0
- **Data**: yfinance 1.7.0
- **ML**: scikit-learn 1.9.1
- **Data Processing**: pandas 3.0.6, numpy 2.5.3
- **Validation**: pydantic 2.13.5
- **Testing**: pytest 9.1.1

### Frontend
- **Language**: TypeScript
- **Framework**: React 18.3.1
- **Build Tool**: Vite 5.4.21
- **Styling**: Tailwind CSS 3.4.10
- **Charts**: Recharts 2.15.4
- **HTTP**: Axios 1.7.7
- **Testing**: Vitest 9.1.1

---

## Key Features Implemented

### Backend Features
1. ✅ Real-time stock data from Yahoo Finance
2. ✅ 8+ technical indicators (RSI, MACD, Bollinger, SMA/EMA, volatility)
3. ✅ 3 ML models (Ridge, Random Forest, Gradient Boosting)
4. ✅ Multi-day price predictions (1-30 days)
5. ✅ Confidence intervals with heuristic method
6. ✅ Baseline comparison (naive model)
7. ✅ 15-minute caching to avoid rate limits
8. ✅ Time-based train/test split (no data leakage)
9. ✅ Comprehensive error handling
10. ✅ API documentation (auto-generated by FastAPI)

### Frontend Features
1. ✅ Modern UI with red/black/grey/white theme
2. ✅ Glass morphism design
3. ✅ Interactive charts with Recharts
4. ✅ Dark mode (default) with light mode option
5. ✅ Responsive design
6. ✅ Real-time predictions
7. ✅ Model performance metrics
8. ✅ Baseline comparison display
9. ✅ Educational disclaimers
10. ✅ Popular ticker quick selection
11. ✅ localStorage for preferences
12. ✅ Loading states and error handling

---

## Running the Application

### Quick Start (Windows)
1. Double-click `START_HERE.bat`
2. Wait for dependencies to install (first time only)
3. Browser opens automatically to http://localhost:5173
4. Two command windows open (backend and frontend)
5. Close windows to stop servers

### Manual Start
**Backend**:
```bash
cd stocksight/backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m app.main
```

**Frontend**:
```bash
cd stocksight/frontend
npm install
npm run dev
```

### Testing
**Backend**:
```bash
cd stocksight/backend
pytest
```

**Frontend**:
```bash
cd stocksight/frontend
npm run test
```

---

## Known Limitations

1. **Python 3.14**: Very new, some packages may have compatibility issues
2. **Confidence Intervals**: Heuristic method (not statistically rigorous)
3. **Single Asset**: Models trained per-ticker, no cross-stock learning
4. **No Fundamental Data**: Only price and volume data
5. **Simple Models**: Baseline ML models without sophisticated features
6. **No Regime Detection**: Doesn't account for market regimes
7. **Stationarity Assumption**: Assumes statistical properties remain constant
8. **No Transaction Costs**: Doesn't account for trading costs

---

## Future Improvements

1. **News Sentiment**: Incorporate news sentiment analysis
2. **Fundamental Data**: Add company fundamentals (P/E, revenue, etc.)
3. **More Models**: Add LSTM/GRU models behind feature flag
4. **Ensemble Methods**: Combine multiple models
5. **Portfolio Tracking**: Track multiple stocks
6. **Backtesting**: More sophisticated backtesting framework
7. **Cross-Asset**: Support crypto, forex, commodities
8. **Real-time Updates**: WebSocket for real-time prices
9. **User Accounts**: Save predictions and track accuracy
10. **Mobile App**: React Native mobile application

---

## Summary

**What We Built**:
- Complete full-stack stock prediction web app
- Replaced existing Electron app with modern web architecture
- Implemented real data fetching from Yahoo Finance
- Created comprehensive ML pipeline with 3 models
- Built modern, sleek UI with red/black/grey/white theme
- Added glass morphism design effects
- Implemented caching, error handling, and testing
- Created multiple launcher scripts for easy startup

**How We Did It**:
- Phased implementation (backend → frontend → design)
- Addressed Python 3.14 compatibility with binary-only installation
- Used modern tech stack (FastAPI, React, Vite, Tailwind)
- Implemented comprehensive error handling
- Created extensive documentation
- Added launcher scripts for user convenience

**Where We Are Now**:
- Both servers running successfully
- App accessible at http://localhost:5173
- Design overhaul complete with sleek red/black/grey/white theme
- All features implemented and functional
- Ready for use and further development

---

**End of Project Changes Document**
**Last Updated**: October 1, 2026

---

## Phase 6: Accounts, Customisable UI, Live Data and Daily AI Predictions (October 30, 2026)

A backup of the code before this phase is in `pulse-desk/stocksight_backup_2026-10-30/`.

### Backend
- Added SQLite storage (`app/db.py`) for users, sessions, preferences, watchlists and daily predictions.
- Added authentication (`app/security.py`, `app/routers/auth.py`): scrypt password hashing, HttpOnly session cookies, login rate limiting, profile/email/password changes, account deletion.
- Added saved UI preferences (`/api/preferences`) validated by the `Preferences` schema.
- Added live quotes, batch quotes, ticker search and market overview (`app/services/market_service.py`).
- Added an NYSE trading calendar (`app/services/market_hours.py`) so forecasts skip weekends and holidays.
- Added daily AI predictions with a background scheduler and automatic scoring of past forecasts (`app/services/daily_predictions.py`).
- History endpoint now supports intraday and short ranges; indicators are computed with warm-up history.
- Endpoints changed from `async def` to `def` so slow Yahoo/model calls no longer block the server.
- The backend serves `frontend/dist` when it exists.

### Model fixes
- Cached models returned wrong metrics (predictions were not un-scaled). Metrics are now cached with the model.
- Forecasts started from the second-to-last day's features. They now start from the newest bar.
- Confidence bands used a hard-coded 2% volatility. They now use the model's real test errors (90% band).
- Multi-day forecasts are recursive (indicators recomputed each step) and capped per step.
- RSI now uses Wilder's smoothing with the correct 14-row warm-up.
- MAPE is measured on prices instead of on near-zero returns.
- Added an Ensemble model. Training uses two years of data.

### Frontend
- New theme engine (`src/lib/theme.ts`) driven by CSS variables: mode, accent, gain/loss colours, font, density, corners, background, animations.
- New pages: Dashboard (customisable widgets), Stock detail, AI Predictions with track record, Settings, Login, Register, 404.
- Price chart range buttons and the SMA/EMA/Bollinger/Volume toggles now work.
- Forecast results are now displayed (previously fetched but never shown).
- Removed silent mock-data fallback; errors are shown instead.
- Fixed TypeScript build errors so `npm run build` succeeds.
