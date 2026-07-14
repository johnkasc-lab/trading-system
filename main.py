"""
main.py
Orchestrates the full pipeline:
  1. Fetch 5 years of OHLCV for every ticker in UNIVERSE (real data via yfinance)
  2. Run every strategy in STRATEGY_REGISTRY against every ticker
  3. Compute performance metrics for each (ticker, strategy) pair
  4. Rank everything and save a leaderboard CSV + per-ticker best-strategy report

Usage (on a machine with internet access):
    pip install -r requirements.txt
    python main.py
"""
import argparse
import pandas as pd

from strategies import STRATEGY_REGISTRY
from backtester import run_backtest
from metrics import summarize

UNIVERSE = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "SPY",
            "JPM", "JNJ"]


def run_pipeline(data: dict, initial_capital: float = 100_000) -> pd.DataFrame:
    """data: {ticker: OHLCV DataFrame}. Returns a leaderboard DataFrame."""
    rows = []
    for ticker, df in data.items():
        if len(df) < 260:  # need at least ~1yr of data to be meaningful
            continue
        for strat_name, strat_fn in STRATEGY_REGISTRY.items():
            try:
                signal = strat_fn(df)
                result = run_backtest(df, signal, initial_capital=initial_capital)
                m = summarize(result["equity_curve"], result["returns"], result["trades"])
                m["Ticker"] = ticker
                m["Strategy"] = strat_name
                rows.append(m)
            except Exception as e:
                print(f"[ERROR] {ticker}/{strat_name}: {e}")

    leaderboard = pd.DataFrame(rows)
    cols = ["Ticker", "Strategy", "CAGR", "Sharpe", "Sortino", "MaxDrawdown_%",
            "Calmar", "WinRate_%", "Trades", "FinalEquity"]
    leaderboard = leaderboard[cols].sort_values("Sharpe", ascending=False).reset_index(drop=True)
    return leaderboard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", type=int, default=5)
    parser.add_argument("--synthetic", action="store_true",
                         help="Use synthetic data (for environments without internet access)")
    args = parser.parse_args()

    if args.synthetic:
        from synthetic_data import generate_universe
        data = generate_universe(UNIVERSE, years=args.years)
    else:
        from data_fetcher import fetch_universe
        data = fetch_universe(UNIVERSE, years=args.years)

    leaderboard = run_pipeline(data)
    leaderboard.to_csv("leaderboard.csv", index=False)
    print(leaderboard.head(20).to_string(index=False))

    best_per_ticker = (
        leaderboard.sort_values("Sharpe", ascending=False)
        .groupby("Ticker")
        .first()
        .reset_index()
    )
    best_per_ticker.to_csv("best_strategy_per_ticker.csv", index=False)
    print("\nBest strategy per ticker:")
    print(best_per_ticker.to_string(index=False))


if __name__ == "__main__":
    main()
