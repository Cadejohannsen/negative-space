import sys, pickle
sys.path.insert(0, '.')
import yfinance as yf
from app.services.market_hours import drop_incomplete_bar
EXTRA = """LLY ABBV MRK PFE TMO ABT DHR BMY AMGN GILD CVX COP SLB EOG CAT DE HON GE UPS RTX LMT BA MMM UNP IBM
INTC CSCO QCOM TXN INTU AMAT MU LRCX NOW PYPL MCD SBUX NKE LOW TGT TJX BKNG GS MS C WFC AXP BLK SCHW CB PGR
MDLZ MO PM CL KMB GIS T VZ CMCSA TMUS NEE DUK SO D AMT PLD CCI SPG LIN APD SHW ECL F GM""".split()
raw = yf.download(EXTRA, period="10y", interval="1d", group_by="ticker", auto_adjust=True, progress=False, threads=True)
frames = {}
for t in EXTRA:
    try:
        f = raw[t].dropna(how="all")[["Open","High","Low","Close","Volume"]].dropna()
    except KeyError:
        continue
    if len(f) > 1000:
        frames[t] = drop_incomplete_bar(f)
print(len(frames), "extra tickers;", sorted(set(EXTRA) - set(frames)))
pickle.dump(frames, open(sys.argv[1], "wb"))
