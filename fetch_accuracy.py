"""
Fetches today's AI accuracy data from the StockSight backend and appends it
to accuracy_log.txt in the same directory as this script.

Run manually:  python fetch_accuracy.py
Schedule it:   use run_accuracy_fetch.bat with Windows Task Scheduler (see README).

The backend must be running on localhost:8000.
"""
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

BASE_URL = "http://localhost:8000"
LOG_FILE = Path(__file__).parent / "accuracy_log.txt"


def fetch(path: str) -> dict:
    url = f"{BASE_URL}{path}"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.URLError as e:
        print(f"ERROR: Could not reach {url} — {e}")
        print("Make sure the StockSight backend is running (port 8000).")
        sys.exit(1)


def fmt_pct(value, decimals=1) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}%"


def fmt_price(value) -> str:
    if value is None:
        return "N/A"
    return f"${value:,.2f}"


def fmt_return(value) -> str:
    if value is None:
        return "N/A"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value * 100:.2f}%"


def build_report(track: dict, daily: dict) -> str:
    now = datetime.now()
    lines = []
    sep = "=" * 70

    lines.append(sep)
    lines.append(f"  STOCKSIGHT ACCURACY SNAPSHOT — {now.strftime('%A, %B %d %Y  %H:%M')}")
    lines.append(sep)

    # ── Overall track record ──────────────────────────────────────────────────
    lines.append("")
    lines.append(f"OVERALL TRACK RECORD  (model: {track.get('model', 'unknown')})")
    lines.append("-" * 40)
    lines.append(f"  Next-day direction correct : {fmt_pct(track['hit_rate_1d'])}  "
                 f"({track['evaluated_1d']} forecasts scored, always-up {fmt_pct(track.get('always_up_1d'))})")
    lines.append(f"  5-day direction correct    : {fmt_pct(track['hit_rate_5d'])}  "
                 f"({track['evaluated_5d']} forecasts scored, always-up {fmt_pct(track.get('always_up_5d'))})")
    lines.append(f"  5-day close inside range   : {fmt_pct(track['within_band_5d'])}  "
                 f"(target ~90%)")
    if "signal_calls_5d" in track:
        lines.append(f"  Bullish/Bearish calls right: {fmt_pct(track.get('signal_hit_rate_5d'))}  "
                     f"({track['signal_calls_5d']} calls scored, 5 days)")

    backtest = track.get("backtest") or {}
    for h, v in (backtest.get("horizons") or {}).items():
        lines.append(f"  Validation year ({h})      : {fmt_pct(v['accuracy'])}  "
                     f"(always-up {fmt_pct(v['always_up'])}, {v['start']} to {v['end']})")

    for m in track.get("earlier_models", []):
        lines.append("")
        lines.append(f"  Earlier model {m['model']} ({m['first_date']} to {m['last_date']}):")
        lines.append(f"    next day {fmt_pct(m['hit_rate_1d'])} of {m['evaluated_1d']} "
                     f"(always-up {fmt_pct(m.get('always_up_1d'))}), "
                     f"5 days {fmt_pct(m['hit_rate_5d'])} of {m['evaluated_5d']}, "
                     f"inside range {fmt_pct(m['within_band_5d'])}")

    # ── Today's predictions summary ───────────────────────────────────────────
    preds = daily.get("predictions", [])
    as_of = daily.get("as_of_date") or "unknown"
    lines.append("")
    lines.append(f"TODAY'S PREDICTIONS  (as of {as_of}, {len(preds)} tickers)")
    lines.append("-" * 40)

    if preds:
        bullish = [p for p in preds if p["signal"] == "Bullish"]
        bearish = [p for p in preds if p["signal"] == "Bearish"]
        neutral = [p for p in preds if p["signal"] == "Neutral"]
        lines.append(f"  Bullish: {len(bullish)}  |  Bearish: {len(bearish)}  |  Neutral: {len(neutral)}")

        # Top 5 bullish (highest 5-day expected return)
        top_bulls = sorted(bullish, key=lambda p: p["expected_return_5d"], reverse=True)[:5]
        if top_bulls:
            lines.append("")
            lines.append("  TOP 5 BULLISH (5-day expected return)")
            lines.append(f"  {'Ticker':<8} {'Close':>8} {'Pred 5d':>10} {'Return':>8}  {'Backtest':>10}")
            lines.append(f"  {'-'*7:<8} {'-'*7:>8} {'-'*9:>10} {'-'*7:>8}  {'-'*9:>10}")
            for p in top_bulls:
                lines.append(
                    f"  {p['ticker']:<8} {fmt_price(p['last_close']):>8} "
                    f"{fmt_price(p['pred_5d']):>10} {fmt_return(p['expected_return_5d']):>8}  "
                    f"{fmt_pct(p['backtest_dir_accuracy']):>10}"
                )

        # Top 5 bearish (most negative 5-day expected return)
        top_bears = sorted(bearish, key=lambda p: p["expected_return_5d"])[:5]
        if top_bears:
            lines.append("")
            lines.append("  TOP 5 BEARISH (5-day expected return)")
            lines.append(f"  {'Ticker':<8} {'Close':>8} {'Pred 5d':>10} {'Return':>8}  {'Backtest':>10}")
            lines.append(f"  {'-'*7:<8} {'-'*7:>8} {'-'*9:>10} {'-'*7:>8}  {'-'*9:>10}")
            for p in top_bears:
                lines.append(
                    f"  {p['ticker']:<8} {fmt_price(p['last_close']):>8} "
                    f"{fmt_price(p['pred_5d']):>10} {fmt_return(p['expected_return_5d']):>8}  "
                    f"{fmt_pct(p['backtest_dir_accuracy']):>10}"
                )
        ranked = [p for p in preds if p.get("prob_up_5d") is not None]
        if ranked:
            ranked.sort(key=lambda p: p["prob_up_5d"], reverse=True)
            lines.append("")
            lines.append("  HIGHEST / LOWEST CHANCE UP (5 days)")
            for p in ranked[:3] + ranked[-3:]:
                lines.append(f"  {p['ticker']:<8} {fmt_pct(p['prob_up_5d'] * 100)}")
    else:
        lines.append("  No predictions available yet for today.")

    # ── Recent scored forecasts ───────────────────────────────────────────────
    recent = track.get("recent", [])[:10]
    if recent:
        lines.append("")
        lines.append("LAST 10 SCORED FORECASTS")
        lines.append("-" * 40)
        lines.append(f"  {'Date':<12} {'Ticker':<8} {'Close':>8} {'Pred 1d':>9} {'Actual 1d':>10}  Result")
        lines.append(f"  {'-'*11:<12} {'-'*7:<8} {'-'*7:>8} {'-'*8:>9} {'-'*9:>10}  ------")
        for r in recent:
            if r.get("actual_1d") is None:
                continue
            hit = (r["pred_1d"] - r["last_close"]) * (r["actual_1d"] - r["last_close"]) > 0
            result = "RIGHT" if hit else "wrong"
            lines.append(
                f"  {r['as_of_date']:<12} {r['ticker']:<8} "
                f"{fmt_price(r['last_close']):>8} {fmt_price(r['pred_1d']):>9} "
                f"{fmt_price(r['actual_1d']):>10}  {result}"
            )

    lines.append("")
    lines.append(sep)
    lines.append("")
    return "\n".join(lines)


def main():
    print("Fetching track record...")
    track = fetch("/api/predictions/track-record")

    print("Fetching daily predictions...")
    daily = fetch("/api/predictions/daily")

    report = build_report(track, daily)

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(report)

    print(f"Done. Appended to: {LOG_FILE}")
    print()
    print(report)


if __name__ == "__main__":
    main()
