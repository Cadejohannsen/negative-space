"""
GDELT search terms for each ticker.

GDELT indexes news by text, not by ticker, so each stock is found by its company
name and ticker symbol. Terms are kept specific ("Apple Inc", not "Apple") so that
unrelated stories (fruit, the Visa travel document) are less likely to match.
ETFs are matched on the index they track, so their news is market-wide news.
"""
NEWS_QUERIES = {
    "SPY": '("S&P 500" OR "S&P500")',
    "QQQ": '("Nasdaq 100" OR "Nasdaq-100")',
    "AAPL": '("Apple Inc" OR AAPL OR "Apple shares" OR "Apple stock")',
    "MSFT": '(Microsoft OR MSFT)',
    "NVDA": '(Nvidia OR NVDA)',
    "GOOGL": '(Alphabet OR GOOGL OR "Google parent")',
    "AMZN": '("Amazon.com" OR AMZN OR "Amazon shares" OR "Amazon stock")',
    "META": '("Meta Platforms" OR "Meta shares" OR "Meta stock")',
    "TSLA": '(Tesla OR TSLA)',
    "AVGO": '(Broadcom OR AVGO)',
    "BRK-B": '("Berkshire Hathaway")',
    "JPM": '(JPMorgan OR "JP Morgan")',
    "V": '("Visa Inc" OR "Visa shares" OR "Visa stock")',
    "MA": '(Mastercard)',
    "UNH": '(UnitedHealth)',
    "XOM": '("Exxon Mobil" OR ExxonMobil OR Exxon)',
    "JNJ": '("Johnson & Johnson" OR "Johnson and Johnson")',
    "WMT": '(Walmart)',
    "PG": '("Procter & Gamble" OR "Procter and Gamble")',
    "HD": '("Home Depot")',
    "COST": '(Costco)',
    "NFLX": '(Netflix)',
    "AMD": '("Advanced Micro Devices" OR "AMD shares" OR "AMD stock")',
    "DIS": '("Walt Disney" OR "Disney shares" OR "Disney stock")',
    "BAC": '("Bank of America")',
    "KO": '("Coca-Cola" OR "Coca Cola")',
    "PEP": '(PepsiCo)',
    "CRM": '(Salesforce)',
    "ORCL": '("Oracle Corp" OR "Oracle shares" OR "Oracle stock" OR ORCL)',
    "ADBE": '(Adobe)',
    "BA": '(Boeing)',
}

GDELT_FILTERS = "sourcelang:english"


def query_for(ticker: str) -> str | None:
    q = NEWS_QUERIES.get(ticker)
    return f"{q} {GDELT_FILTERS}" if q else None
