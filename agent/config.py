"""
config.py
Market-hours logic and universe definitions for US (NYSE/NASDAQ) and India
(NSE/BSE). All times are checked against real-world timezones using pytz.
"""
from datetime import datetime, time
import pytz

MARKETS = {
    "US": {
        "tz": "America/New_York",
        "open": time(9, 30),
        "close": time(16, 0),
        "weekdays": {0, 1, 2, 3, 4},  # Mon-Fri
    },
    "INDIA": {
        "tz": "Asia/Kolkata",
        "open": time(9, 15),
        "close": time(15, 30),
        "weekdays": {0, 1, 2, 3, 4},
    },
}

# Yahoo Finance tickers: Indian symbols need .NS (NSE) or .BO (BSE) suffix
UNIVERSE = {
    "US": ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "SPY", "JPM", "JNJ"],
    "INDIA": ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
              "TATAMOTORS.NS", "SBIN.NS", "LT.NS", "ITC.NS", "^NSEI"],  # ^NSEI = Nifty 50 index
}


def market_status(market: str, now: datetime = None) -> dict:
    """Returns {'is_open': bool, 'local_time': datetime, 'market': str}"""
    cfg = MARKETS[market]
    tz = pytz.timezone(cfg["tz"])
    now = (now or datetime.now(pytz.utc)).astimezone(tz)
    is_weekday = now.weekday() in cfg["weekdays"]
    is_open = is_weekday and cfg["open"] <= now.time() <= cfg["close"]
    return {"is_open": is_open, "local_time": now, "market": market}


def any_market_open(now: datetime = None) -> list:
    """Returns list of market names currently open (could be both, one, or none)."""
    return [m for m in MARKETS if market_status(m, now)["is_open"]]
