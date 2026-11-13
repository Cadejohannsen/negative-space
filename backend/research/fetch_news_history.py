"""
Backfill GDELT news history (2017 onward) into the app database.

Usage (from stocksight/backend):  venv/Scripts/python.exe research/fetch_news_history.py
Safe to rerun: only days not yet stored are fetched.
"""
import logging
import sys

sys.path.insert(0, ".")
from app.config import DAILY_UNIVERSE  # noqa: E402
from app.db import get_conn, init_db  # noqa: E402
from app.services import news_service  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
init_db()
result = news_service.update(DAILY_UNIVERSE)
print("OK:", len(result["ok"]), "FAILED:", result["failed"], "SKIPPED:", result["skipped"])
with get_conn() as conn:
    for r in conn.execute("SELECT ticker, COUNT(*) n, MIN(day) a, MAX(day) b, SUM(articles) s FROM news_daily GROUP BY ticker"):
        print(dict(r))
