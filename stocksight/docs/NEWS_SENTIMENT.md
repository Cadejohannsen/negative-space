# News Sentiment — Does It Improve MarketMag's Forecasts?

**Date:** November 13, 2026
**Short answer so far: no.** Adding news inputs changed the hit rates by 0.1 points or less, and the
model with news did **not** beat "always guess up". These results cover 10 of the 30 stocks so far:
GDELT's rate limit blocked the download for the other 20 (see Limits).

The news inputs are **off by default** (`USE_NEWS_FEATURES=false`), so the app behaves exactly as before.

## Results: the year simulation, with and without news

Same 252 trading days (Nov 12, 2025 – Nov 12, 2026), same price data, same 7,560 forecasts. Each
simulated evening retrains the model from scratch on data up to that day. Scored with the live track
record's own code.

### All 30 stocks (news inputs for 10 of them; "unknown" for the other 20)

| | Next-day right | 5-day right | Price inside range (target 90%) | Bullish calls right |
|---|---|---|---|---|
| Without news | 50.5% | 51.6% | 88.9% | 43.9% (1,199 calls) |
| With news | 50.6% | 51.7% | 89.0% | 44.1% (1,221 calls) |
| Always guess "up" | 50.6% | 51.7% | — | — |

### Only the 10 stocks that had news

AAPL, AMZN, AVGO, GOOGL, META, MSFT, NVDA, QQQ, SPY, TSLA (2,510 next-day forecasts)

| | Next-day right | 5-day right | Price inside range | Bullish calls right |
|---|---|---|---|---|
| Without news | 49.9% | 51.0% | 88.5% | 47.6% (489 calls) |
| With news | 49.8% | 51.0% | 88.6% | 44.0% (562 calls) |
| Always guess "up" | 50.6% | 50.8% | — | — |

### Second half only (May 15 – Nov 12, 2026), decided before the results were seen

| | Next-day right | 5-day right | Price inside range | Bullish calls right |
|---|---|---|---|---|
| Without news | 50.3% | 51.6% | 90.3% | 48.6% (35 calls) |
| With news | 50.6% | 51.9% | 90.3% | 44.7% (47 calls) |
| Always guess "up" | 50.4% | 52.3% | — | — |

The two versions made the same up/down call on **96.1%** of forecasts. Their "chance up" differed by
0.24 percentage points on average. Nothing was tuned after seeing these numbers.

**Plainly:** news did not beat always-up in any window. The small differences are within noise:
with ~7,500 forecasts, a 0.1-point change is about 9 forecasts.

## What was built

| File | What it does |
|---|---|
| `backend/app/services/news_service.py` | Fetches per-day article counts and tone from GDELT, caches them in SQLite, logs every fetch. Retries rate limits, logs failures loudly and stores nothing for days that failed. |
| `backend/app/services/news_queries.py` | The search terms for each stock (company name and ticker). |
| `backend/app/services/news_features.py` | Assigns news to trading sessions without look-ahead and builds the four inputs. |
| `backend/app/services/market_hours.py` | Adds 1 p.m. early closes, two one-off closures and `session_for()`. Also fixes Dec 31, 2021 (Saturday New Year isn't observed on Friday). The calendar now matches every trading day since 2015. |
| `backend/app/services/pooled_model.py` | Adds the news inputs only when news is passed in. With news off, the simulation reproduces the earlier results exactly. |
| `backend/app/services/daily_predictions.py` | With the switch on, fetches news before forecasting and stores forecasts as `pooled_gbm_news`, so they get their own track record. |
| `backend/app/db.py` | New tables `news_daily` and `news_fetch_log`. |
| `backend/app/config.py`, `backend/.env.example` | `USE_NEWS_FEATURES` (default false) and GDELT request spacing. |
| `backend/tests/test_news_alignment.py`, `test_news_features.py` | 19 new tests. The full suite is 65 tests, all passing. |
| `backend/research/` | `fetch_news_history.py` (backfill), `simulate_year.py news` (the news run), `compare_news.py`, `news_experiment.py` + `run_news_experiment.bat` (finishes the experiment). |

### The four inputs

| Input | Meaning |
|---|---|
| `news_sent_1d` | Average tone of the articles assigned to that trading day |
| `news_sent_3d` | Average tone over that day and the two before it |
| `news_count_1d` | Number of articles |
| `news_missing` | 1 when news was fetched and there were none, else 0 |

When news for a day was not fetched, or the fetch failed, all four inputs are empty. "Unknown" is never
turned into "no news" or "neutral".

### No look-ahead

Each piece of news goes to the first trading session whose forecast is made after it was published.
Forecasts are made after the close (4:00 p.m. ET, 1:00 p.m. on early-close days), so:

- An article at 3:59 p.m. counts for that day. One at 4:00 p.m. or later counts for the next trading day.
- Weekend and holiday news rolls forward to the next trading day.

GDELT reports news per UTC day, which ends at 7 or 8 p.m. ET, after the close. So a whole UTC day is
first used by the **next** session. That makes the inputs a day later than they could be, but never early.
Tests cover 3:59 vs 4:01 p.m., exactly 4:00, a Friday evening, a weekend, Thanksgiving, the 1 p.m. close
the day after Thanksgiving, UTC timestamps, and a check that changing later news never changes an
earlier day's inputs.

## Changes from the original plan, and why

1. **GDELT instead of Finnhub.** Finnhub needs an API key, and none was set up. GDELT needs none and has
   history back to January 1, 2017, against about one year on Finnhub's free tier. That longer history
   lets the model learn from news across most of its 10-year training window.
2. **GDELT's own tone score instead of VADER per headline.** Downloading individual GDELT headlines
   returns at most 250 per request at one request every 5 seconds. Big names get 250–330 articles a day,
   so a year for 30 stocks would take more than 20 hours. GDELT's timeline mode gives each day's article
   count and average tone in about two requests per stock, covering every article.
3. **No headline table yet.** The "score per article" table wasn't needed for GDELT's daily tone. To use
   VADER or FinBERT later, add a headline source (for example Finnhub with a key) that writes the same
   daily columns (`day`, `articles`, `tone`). `news_features.session_of_article()` already handles
   per-article timestamps.

## Limits hit

- **GDELT rate limit.** After the first 10 stocks, GDELT refused nearly every request for more than an
  hour, even with 30 seconds between requests. The other 20 stocks have no stored news yet, so their
  inputs are "unknown". Double-click `backend/research/run_news_experiment.bat` later. It fetches the
  rest slowly, reruns the news simulation with all 30 and writes `docs/simulation/news_comparison.json`.
- **GDELT gaps.** GDELT has no record of 47 days since 2017 (including Nov 1–2, 2026). Those days' news
  is "unknown", not zero.
- **Article volume has shrunk.** GDELT tracked about 428,000 articles a day in 2017 and about 22,000 now,
  so `news_count_1d` isn't comparable across years. It was kept as specified, not adjusted after the fact.
- **Search terms are approximate.** GDELT matches text, not tickers. ETFs (SPY, QQQ) match their index
  name, so their news is market-wide. Some recent counts are small (Apple: 1–10 matching articles a day).
- **Daily news jobs would be slow.** With the switch on, the daily job makes about 60 GDELT requests;
  under the current rate limit that can take a long time. That is one more reason to leave it off.

Raw numbers: `docs/simulation/news_comparison_partial.json` (this run) and, once the full run finishes,
`docs/simulation/news_comparison.json`.
