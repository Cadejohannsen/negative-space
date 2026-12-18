# Making the AI More Accurate — What Was Tested and What Changed

**Date:** November 10, 2026
**Short version:** The daily forecasts now come from a new model. Over a 2-year
test it calls direction more often correctly than the old one (51.6% vs 49.8% next
day, 52.8% vs 48.1% over 5 days), and its price range now holds the real price
about 90% of the time instead of about 80%. The gain comes mostly from the model
learning that stocks rise slightly more often than they fall. It does **not** beat
simply guessing "up" every day, and nothing tested here did.

---

## 1. Where we started

The live track record (Oct 29 – Nov 9, 2026) was:

| Measure | Old model | "Always up" on the same forecasts |
|---|---|---|
| Next-day direction | 46.7% (150) | 53.3% |
| 5-day direction | 41.7% (60) | 46.7% |
| 5-day price inside range (target 90%) | 60.0% (60) | — |

All 150 forecasts came from only 5 trading days. On a given day most stocks move
together, so this was really about 5 data points, not 150. Too few to judge a model,
which is why everything below was tested on 2 years of history instead.

## 2. What other projects do

| Finding | Source |
|---|---|
| Realistic directional accuracy for daily stock prediction is about 50–55%. Results far above that usually come from a data leak (random train/test split or features that contain the future). | [Stock Direction Predictor (GitHub)](https://github.com/RandomCatUser/Stock-Direction-Predictor); [SPY walk-forward benchmark (arXiv)](https://arxiv.org/pdf/2608.26106) |
| Tree models (random forests, gradient boosting) are the strongest standard tools, and they work best when trained on many stocks at once, using momentum, volatility and liquidity signals. | [Gu, Kelly & Xiu, *Empirical Asset Pricing via Machine Learning* (NBER / Review of Financial Studies 2020)](https://nber.org/papers/w25398) |
| Inputs from the wider market (index returns, other assets) are commonly added. | [Quantum vs classical benchmark (arXiv)](https://arxiv.org/pdf/2601.03802); [Brunel thesis using S&P 500 and VIX](https://bura.brunel.ac.uk/handle/2438/30054?mode=full) |
| Letting a model skip low-confidence calls ("abstaining", "meta-labeling") can raise accuracy on the calls it does make. Warning: it can also hide failures, so you must report how many calls were skipped. | [Meta-labeling (Wikipedia)](https://en.wikipedia.org/wiki/Meta-Labeling); [Selective classification on stocks (arXiv 2110.14914)](https://pdf.arxiv.org/pdf/2110.14914); [VIX regime study (arXiv)](https://arxiv.org/html/2510.26353v1) |
| Technical indicators alone often do no better than a naive guess for next-day direction. | [Pinto, ISCTE master's thesis](https://repositorio.iscte-iul.pt/bitstream/10071/27493/1/master_afonso_santos_pinto.pdf) |

## 3. How the ideas were tested

A **walk-forward backtest** replays history one day at a time:

- Test period: **Nov 11, 2024 – Nov 10, 2026** (about 500 trading days × 30 stocks = 15,000 forecasts per method).
- Every model is retrained regularly using **only data from before the day it predicts**.
- For 5-day targets there is a 5-day gap between training and testing, so no training answer overlaps the test.
- Settings that had to be chosen (calibration, range width) were chosen on a separate **validation year** before the test period, never on the test itself.
- Every method is compared to **"always predict up"**. A model that can't beat it has not learned anything useful about direction.

Scripts and their raw output are in [`backend/research/`](../backend/research/).

## 4. Results

### Next-day direction (15,000 forecasts)

| Method | Correct |
|---|---|
| Always predict up | 51.6% |
| **New: calibrated pooled model** | **51.6%** |
| Pooled gradient boosting (uncalibrated) | 51.2% |
| Pooled ridge regression | 50.7% |
| Momentum ("tomorrow repeats today") | 49.8% |
| **Old: one random forest per stock** | **49.8%** |

### 5-day direction and range (same 3,000 forecasts, every 5th day)

| Method | 5-day direction | Price inside 90% range |
|---|---|---|
| Always predict up | 53.5% | — |
| **New model** | **52.8%** | **89.6%** |
| **Old model** (predicts 1 day, five times over) | **48.1%** | **80.1%** |

Across all 14,880 five-day forecasts the new model scored 53.0% (always-up 53.0%).

### Ideas that did not help

| Idea | Result |
|---|---|
| Training on 75 extra large-cap stocks (105 total) | Slightly worse (50.4% next day vs 51.2%) |
| "Lean up unless clearly bearish", tuned on the validation year | The tuning picked "always up" almost every time |
| Only counting the model's most confident 25% of calls | 53.4% next day / 53.3% 5-day, barely above always-up |
| Predicting whether a stock beats the S&P 500 | 51.5% next day (naive guess 50.8%), no edge over 5 days |
| Ranking stocks and picking the top 5 | Top 5 did not reliably beat bottom 5 |

**Conclusion:** with only price and volume data, there is very little to find in
daily direction beyond the market's slow upward drift. Calibration made that
visible: once the model's probabilities were corrected, they barely move away
from about 52% "up".

## 5. What changed in the app

| Before | After |
|---|---|
| One random forest per stock, ~360 training days each | **One model for all 30 stocks**, ~10 years each (~68,000 rows) |
| Inputs from the stock alone, including raw dollar prices | 42 scale-free inputs (returns, ratios, volatility) **plus S&P 500 and VIX** |
| Predicts a price change, then repeats for 5 days | Predicts the **chance of closing higher**, with a **separate 5-day model** |
| Range assumed normal ("bell curve") errors | Range width **measured on the validation year** so it covers ~90% |
| Bullish/Bearish for any small predicted move | Bullish/Bearish only at a **55% or higher** chance; otherwise Neutral |
| Scoreboard mixed every model, with no baseline | Scoreboard is **per model**, with the **always-up baseline** beside each hit rate |

Files:

- [`backend/app/services/pooled_model.py`](../backend/app/services/pooled_model.py): the new model.
- [`backend/app/services/daily_predictions.py`](../backend/app/services/daily_predictions.py): the daily run, now using it, with the new scoreboard.
- [`backend/app/db.py`](../backend/app/db.py): adds `prob_up_1d` / `prob_up_5d` columns (existing rows are kept).
- [`frontend/src/pages/Predictions.tsx`](../frontend/src/pages/Predictions.tsx): the "Chance up" column, baselines, and the earlier model's record.
- [`fetch_accuracy.py`](../fetch_accuracy.py): the daily log now includes the baselines and the validation year.
- [`backend/tests/test_pooled_model.py`](../backend/tests/test_pooled_model.py): includes a test that features never use future prices.

The interactive forecast on each stock's page (pick a model and a horizon) is unchanged.

Backups of every changed file and the database are in
[`_backup_before_new_model/`](../_backup_before_new_model/).

## 6. What to expect from here

- Most days, most stocks will show **Neutral** with a 51–53% chance up. That is the
  model being honest about how little it knows, not a bug.
- The live hit rate will track the share of stocks that rose. In a rising market it
  will sit above 50%; in a falling market it will drop below 50%. Compare it to the
  always-up figure next to it, not to 50%.
- It takes **weeks of live forecasts** before the track record means much.

## 7. Ideas for real gains later

These need data the app does not have yet:

1. **Earnings dates and surprises.** Big, somewhat predictable moves happen around earnings.
2. **News and sentiment.** Most surprise moves come from news.
3. **Fundamentals** (valuation, profit growth). These matter more over weeks or months than over days.
4. **Longer horizons** (1–3 months). The research finds more signal there than in single days.

*For education only. Not financial advice.*
