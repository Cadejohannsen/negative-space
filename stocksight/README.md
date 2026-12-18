# MarketMag - AI Stock Prediction Web App

A full-stack web app that shows up-to-date stock data from Yahoo Finance and publishes AI price forecasts every trading day. Users can create accounts, keep a watchlist, and customise how the whole site looks. **For educational purposes only.**

## ⚠️ Disclaimer

This tool is for educational purposes only. It is NOT financial advice. The models are simple and frequently wrong. Never use them for real trading decisions.

## 🚀 Quick Start (Windows)

Double-click **`START_HERE.bat`**. It installs anything missing, starts the backend and frontend, and opens http://localhost:5173.

## 🗂️ What's in this folder

> The app is called **MarketMag**; the project folder is named **stocksight**, its original working name. Both refer to the same project.

| Item | What it is | Purpose |
|---|---|---|
| `START_HERE.bat` | One-click Windows launcher | Installs dependencies if needed, starts both servers, opens the browser. **Use this to run the app** |
| `start.bat`, `start.ps1`, `launcher.py` | Alternative launchers (batch, PowerShell, Python) | Other ways to start the same app |
| [`backend/`](backend/) | Python FastAPI server | Market data, AI models, accounts, daily prediction job, SQLite database |
| ↳ `backend/app/` | The server's source code | Everything the running app uses |
| ↳ `backend/tests/` | pytest test suite | Checks the API, login, features and that the models don't "peek" at future data |
| ↳ [`backend/research/`](backend/research/) | Offline experiments | Backtests and simulations used to choose and validate the AI model. Not part of the running app |
| [`frontend/`](frontend/) | React + TypeScript + Vite website | Everything you see in the browser: charts, dashboard, settings, login |
| [`docs/`](docs/) | Write-ups and diagrams | Architecture diagram, model accuracy study, news-sentiment experiment, one-year simulation results |
| [`presentation/`](presentation/) | MVP slide deck | Slides presenting the project (problem, architecture, model, results, demo) |
| [`tools/`](tools/) | Helper scripts | `log_prompt.py` adds dated entries to `PROMPT_LOG.txt` |
| `fetch_accuracy.py`, `run_accuracy_fetch.bat` | Accuracy snapshot script | Pulls the AI's current track record from the running backend and appends it to `accuracy_log.txt` |
| `accuracy_log.txt` | Accuracy history | Saved snapshots of how the daily forecasts performed |
| `PROJECT_CHANGES.md` | Implementation log | What was built and changed, step by step |
| `PROMPT_LOG.txt` | Prompt history | Dated record of every prompt given while building MarketMag |
| `SCROLL_INTRO.md` | Feature guide | How the scroll-driven welcome animation works and how to change it |
| `backend/.env.example` | Settings template | Copy to `backend/.env` to change caching, ports, the model, the scheduler and more |

Not in this repo on purpose: the user database (`backend/data/`), the `.env` file, `node_modules/` and the Python `venv/`. They're created on your machine when you run the app.

## Features

### Live market data (Yahoo Finance via `yfinance`)
- Live quotes with day change, day range, 52-week range, volume and market cap
- Charts for 1D (5-minute bars), 5D, 1M, 6M, YTD, 1Y and 5Y ranges
- Working SMA 20/50, EMA 12/26, Bollinger Band and volume overlays
- Market overview for the S&P 500, Dow, Nasdaq, Russell 2000 and VIX, with market open/closed status
- Ticker search with autocomplete for stocks, ETFs, indices and crypto
- Prices auto-refresh while you browse; the interval is a user setting

### AI predictions
- Four models: Ridge, Random Forest, Gradient Boosting and an Ensemble of all three
- Forecast any ticker 1-30 trading days ahead, with a 90% confidence range
- Bullish / Bearish / Neutral signal, plus accuracy measured on unseen recent data versus a baseline
- **Daily AI predictions:** after every market close a background job downloads the newest prices, retrains, and publishes 1-day and 5-day forecasts for 30 popular stocks plus every symbol in users' watchlists
- **Track record:** older forecasts are automatically scored against the real closing prices

### Accounts
- Sign up, log in, log out, with HttpOnly session cookies and scrypt-hashed passwords
- Login rate limiting, change password (logs out other devices), change email (requires password), delete account
- Per-user watchlist and saved preferences that sync across devices

### Customisable UI (Settings page)
- Dark, light, or match-system theme
- Any accent colour (10 presets or a custom colour picker)
- Gain/loss colours: green/red, colour-blind-friendly blue/orange, or monochrome
- Font (Poppins + Bebas, Inter, System, Monospace), density, corner style, background (space photo, accent gradient, solid), animations on/off
- Chart style (area or line) and which indicators show by default
- Dashboard widgets: show, hide and reorder Market overview, AI picks, Watchlist and Quick predict
- Default chart range, AI model, forecast horizon and refresh interval

Guests can customise too; settings live in the browser and move to the account on sign-up.

## Pages

| Path | Page |
|---|---|
| `/` | Landing page with live market strip and today's top AI picks |
| `/dashboard` | Customisable dashboard |
| `/stock/:ticker` | Quote, chart, AI forecast and the daily AI calls for that stock |
| `/predictions` | Today's AI predictions for every tracked stock, plus the track record |
| `/settings` | Appearance, Dashboard, Data & AI, and Account tabs |
| `/login`, `/register` | Authentication |
| `/about`, `/contact` | Info pages |

## How the model works

1. **Data:** two years of daily OHLCV bars from Yahoo Finance.
2. **Features:** returns, SMA/EMA, RSI (Wilder), MACD, Bollinger Bands, volatility, volume change and lagged prices (28 features).
3. **Target:** next-day return, because returns are more stable than raw prices.
4. **Split:** the newest 20% of history is held out. Scalers are fit on training rows only.
5. **Forecasting:** one day at a time. Each predicted close is appended to the history and indicators are recomputed before the next day. Each step is capped at two typical errors so forecasts cannot run away.
6. **Confidence range:** `price × exp(±1.645 × test-error std × √day)`, a 90% band that widens with time.
7. **Baseline:** "tomorrow repeats today's move". A model beats it only with a lower error *and* an equal or better direction hit rate.
8. **Dates:** forecasts land on real NYSE trading days (weekends and market holidays skipped).

### Limitations
- Only price and volume are used, not news, earnings or fundamentals.
- Daily returns are mostly noise; direction hit rates near 50% are normal.
- Confidence ranges assume errors behave like the recent past.
- Yahoo Finance is an unofficial source and can be delayed, rate-limited or briefly unavailable.

## Project structure

```
stocksight/
├── START_HERE.bat / start.bat / start.ps1 / launcher.py   # launchers
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, scheduler start-up, serves frontend/dist if built
│   │   ├── config.py            # settings, model list, daily ticker universe
│   │   ├── db.py                # SQLite schema (users, sessions, settings, watchlist, predictions)
│   │   ├── security.py          # password hashing, sessions, rate limiting
│   │   ├── schemas.py           # request/response models, Preferences
│   │   ├── routers/
│   │   │   ├── auth.py          # /api/auth/*, /api/preferences
│   │   │   └── market.py        # quotes, history, search, predict, daily predictions, watchlist
│   │   └── services/
│   │       ├── data_service.py      # Yahoo downloads + cache
│   │       ├── market_service.py    # quotes, search, market overview
│   │       ├── market_hours.py      # NYSE calendar and open/closed status
│   │       ├── features.py          # technical indicators
│   │       ├── model_service.py     # training, evaluation, forecasting
│   │       └── daily_predictions.py # daily job, scoring, scheduler
│   ├── data/marketmag.db        # created automatically (git-ignored)
│   └── tests/                   # pytest suite
└── frontend/
    └── src/
        ├── context/             # AuthContext, PreferencesContext
        ├── lib/                 # theme engine, formatting
        ├── components/          # charts, navigation, search, widgets/
        └── pages/               # Home, Dashboard, StockDetail, Predictions, Settings, Login, Register...
```

## Manual setup

### Backend
```bash
cd stocksight/backend
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python -m app.main             # http://localhost:8000, API docs at /docs
```

### Frontend (development)
```bash
cd stocksight/frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api to port 8000)
```

### Single-server production mode
```bash
cd stocksight/frontend && npm run build
cd ../backend && python -m app.main
```
The backend serves the built site at http://localhost:8000. If you deploy behind HTTPS, set `COOKIE_SECURE=true`. Rebuild the frontend after changing frontend code, or the backend keeps serving the old build.

## Configuration (`backend/.env`)

See `backend/.env.example`. The most useful options are listed below.

| Variable | Default | Meaning |
|---|---|---|
| `TRAINING_PERIOD` | `2y` | History used to train models |
| `QUOTE_CACHE_TTL` | `60` | Seconds live quotes are cached |
| `ENABLE_SCHEDULER` | `true` | Run daily AI predictions automatically |
| `DAILY_MODEL` | `random_forest` | Model used for daily predictions |
| `DATABASE_PATH` | `backend/data/marketmag.db` | SQLite file |
| `COOKIE_SECURE` | `false` | Set `true` when served over HTTPS |

## API overview

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | – | Create account (optionally with initial preferences) |
| POST | `/api/auth/login` / `/api/auth/logout` | – | Session cookie in / out |
| GET, PATCH, DELETE | `/api/auth/me` | ✓ | Profile, update profile, delete account |
| POST | `/api/auth/change-password` | ✓ | Change password |
| GET, PUT | `/api/preferences` | ✓ | UI preferences |
| GET, POST | `/api/watchlist`, DELETE `/api/watchlist/{ticker}` | ✓ | Watchlist |
| GET | `/api/quote/{ticker}`, `/api/quotes?tickers=A,B` | – | Live quotes |
| GET | `/api/history?ticker=&period=&interval=` | – | Chart data with indicators |
| GET | `/api/search?q=` | – | Symbol search |
| GET | `/api/market/overview` | – | Indices and market status |
| GET | `/api/predict?ticker=&horizon=&model=` | – | On-demand AI forecast |
| GET | `/api/predictions/daily`, `/api/predictions/track-record`, `/api/predictions/ticker/{t}` | – | Daily AI predictions |
| POST | `/api/predictions/refresh` | ✓ | Start a daily run if one is missing |

Full interactive docs: http://localhost:8000/docs

## Tests

```bash
cd stocksight/backend && pytest          # 41 tests: features, leakage, API, auth, market calendar
cd stocksight/frontend && npm run test   # formatting and theme logic
```

## Troubleshooting

- **No data / 503 errors:** Yahoo Finance may be rate-limiting. Wait a few minutes.
- **"Cannot reach the MarketMag server":** start the backend on port 8000.
- **AI predictions page is empty:** the first daily run starts about 5 seconds after the backend starts and takes under a minute.
- **PowerShell blocks npm:** use `npm.cmd`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
