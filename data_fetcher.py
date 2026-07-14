"""
data_fetcher.py
Free, open-source market data ingestion using yfinance (Yahoo Finance).
Caches to local parquet/csv so 5-year pulls only happen once per ticker.

Run locally (needs internet):  pip install yfinance
"""
import os
import pandas as pd

CACHE_DIR = os.path.join(os.path.dirname(__file__), "data_cache")
os.makedirs(CACHE_DIR, exist_ok=True)


def fetch_ohlcv(ticker: str, years: int = 5, interval: str = "1d") -> pd.DataFrame:
    """
    Fetch OHLCV data for `ticker` for the last `years` years.
    Uses local cache if available and fresh.
    Returns DataFrame indexed by date with columns: Open, High, Low, Close, Volume
    """
    cache_path = os.path.join(CACHE_DIR, f"{ticker}_{years}y_{interval}.parquet")
    if os.path.exists(cache_path):
        try:
            return pd.read_parquet(cache_path)
        except Exception:
            pass

    try:
        import yfinance as yf
    except ImportError:
        raise ImportError(
            "yfinance is not installed. Run: pip install yfinance --break-system-packages"
        )

    df = yf.download(
        ticker,
        period=f"{years}y",
        interval=interval,
        auto_adjust=True,
        progress=False,
    )
    if df.empty:
        raise ValueError(f"No data returned for {ticker}. Check the symbol.")

    # Flatten possible multi-index columns (yfinance sometimes returns these)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]

    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    df.to_parquet(cache_path)
    return df


def fetch_universe(tickers: list, years: int = 5, interval: str = "1d") -> dict:
    """Fetch OHLCV for a list of tickers. Returns {ticker: DataFrame}, skips failures."""
    out = {}
    for t in tickers:
        try:
            out[t] = fetch_ohlcv(t, years=years, interval=interval)
            print(f"[OK]   {t}: {len(out[t])} rows")
        except Exception as e:
            print(f"[SKIP] {t}: {e}")
    return out


if __name__ == "__main__":
    # Example universe - edit as needed
    UNIVERSE = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "SPY"]
    data = fetch_universe(UNIVERSE, years=5)
    print(f"Fetched {len(data)}/{len(UNIVERSE)} tickers.")
