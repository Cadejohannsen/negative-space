# Research: model experiments

**Purpose:** offline experiments used to decide which AI model MarketMag uses and to measure how accurate it really is. **None of this runs inside the app.** Run these scripts by hand from the `backend/` folder.

| File | What it does |
|---|---|
| `download.py` | Downloads 10 years of daily prices for the app's stock list plus the S&P 500 and VIX |
| `download_extra.py` | Downloads 10 years of prices for ~75 more large-cap stocks, used as extra training data |
| `feats.py` | Experimental scale-free features for a pooled model (backtests only) |
| `relative.py` | Tests whether the model can predict which stocks will beat the S&P 500 |
| `backtest.py` | Round 1 walk-forward backtest: the per-stock model vs pooled models vs simple baselines |
| `backtest2.py` | Round 2: pooled direction classifiers, with and without extra training stocks |
| `backtest3.py` | Round 3: pooled classifier with Platt calibration, retrained monthly |
| `current5d.py` | Scores the app's current per-stock 5-day model and its confidence-band coverage |
| `simulate_year.py` | Replays a full year of the daily AI run, hiding future prices each day |
| `simulate_report.py` | Combines the year-simulation chunks into one report |
| `fetch_news_history.py` | Backfills GDELT news history (2017 onward) into the database |
| `news_experiment.py`, `run_news_experiment.bat` | Runs the whole news-sentiment experiment unattended |
| `compare_news.py` | Compares the year simulation with and without news inputs |
| `*.log` | Output from earlier experiment runs |

Results are written up in [`../../docs/`](../../docs/): `MODEL_ACCURACY.md`, `NEWS_SENTIMENT.md` and `simulation/`.
