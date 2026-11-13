# One-year simulation of the daily AI run

Replayed every trading day from **Nov 12, 2025 to Nov 12, 2026** (252 days). Each evening, all later prices were
hidden, the app's own pooled model was retrained from scratch on the previous 10 years, and it forecast 30 stocks.
Forecasts were scored with the same code as the live track record.

| Result | Model | Always guess "up" |
|---|---|---|
| Next-day direction right (7,530 forecasts) | 50.5% | 50.6% |
| 5-day direction right (7,410 forecasts) | 51.6% | 51.7% |
| 5-day close inside the ~90% range | 88.9% | — |
| "Bullish" calls right (1,199 calls, 0 Bearish) | 43.9% | — |

**Did it grow?** No. Its own past-year check went from 52.6% to 50.6%, following how often stocks rose.
Training data stays at ~75,000 rows because the 10-year window drops a day for each day it adds.
Month by month, accuracy matched the share of stocks that rose (lowest 45.3% in March, highest 57.0% in April).

**Problem found:** the Bullish label (55%+ chance up) mostly fired when the past year had been strong, which says
more about last year than about the stock. Those calls were right only 43.9% of the time, mostly wrong during the
March slump. After June the model never reached 55%, so no labels at all.

Files: `simulation.json` (summary, daily and monthly figures), `forecasts.csv` (every forecast with its outcome),
`daily.csv`. Code: `backend/research/simulate_year.py` and `simulate_report.py`.
