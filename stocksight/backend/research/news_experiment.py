"""
Finish the news experiment unattended: backfill news, rerun the news simulation, compare.

Usage (from stocksight/backend):  venv/Scripts/python.exe research/news_experiment.py
Scheduled once overnight by research/run_news_experiment.bat. Safe to rerun.

1. Fetch any stock's GDELT history not yet stored (slowly, to respect its rate limit).
2. If every stock now has news, rerun the year simulation with news (4 processes),
   using the same price snapshot as the run without news.
3. Compare against the run without news and write docs/simulation/news_comparison.json.
If GDELT still refuses some stocks, steps 2-3 run anyway and the report says which
stocks had no news.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("NEWS_REQUEST_SPACING", "30")
os.environ.setdefault("NEWS_MAX_RETRIES", "8")
sys.path.insert(0, ".")
from app.config import DAILY_UNIVERSE  # noqa: E402
from app.db import get_conn, init_db  # noqa: E402
from app.services import news_service  # noqa: E402

HERE = Path("data/news_experiment")
PRICES = HERE / "prices11y.pkl"
NONEWS, NEWS = HERE / "out_nonews", HERE / "out_news_full"
REPORT = Path("../docs/simulation/news_comparison.json")
PY = sys.executable

init_db()
result = news_service.update(DAILY_UNIVERSE)
with get_conn() as conn:
    have = {r[0] for r in conn.execute("SELECT DISTINCT ticker FROM news_daily")}
missing = [t for t in DAILY_UNIVERSE if t not in have]
print("news stored for", len(have), "stocks; missing:", missing, flush=True)

env = dict(os.environ, OMP_NUM_THREADS="3")
procs = [subprocess.Popen([PY, "research/simulate_year.py", str(PRICES), str(NEWS), str(c), "4", "news"], env=env)
         for c in range(4)]
codes = [p.wait() for p in procs]
if any(codes):
    sys.exit(f"simulation failed: exit codes {codes}")
subprocess.run([PY, "research/compare_news.py", str(NONEWS), str(NEWS), str(REPORT)], check=True)
report = json.loads(REPORT.read_text(encoding="utf-8"))
report["stocks_without_news"] = missing
REPORT.write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
print("done:", REPORT)
