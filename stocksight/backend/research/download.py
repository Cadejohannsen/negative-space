import sys, pickle
sys.path.insert(0, '.')
import yfinance as yf
from app.config import DAILY_UNIVERSE
from app.services.market_hours import drop_incomplete_bar
tickers = DAILY_UNIVERSE + ["^GSPC", "^VIX"]
raw = yf.download(tickers, period="10y", interval="1d", group_by="ticker", auto_adjust=True, progress=False, threads=True)
frames = {}
for t in tickers:
    f = raw[t].dropna(how="all")
    f = f[["Open","High","Low","Close","Volume"]].dropna()
    frames[t] = drop_incomplete_bar(f)
    print(t, len(frames[t]), frames[t].index[0].date(), frames[t].index[-1].date())
pickle.dump(frames, open(sys.argv[1], "wb"))
