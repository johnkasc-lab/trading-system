# Open-Source Multi-Strategy Stock Backtesting System

A scalable, 100% free/open-source engine that pulls 5 years of real daily
price data, runs **12 distinct trading logics** against **any list of
tickers**, scores every (ticker × strategy) pair on institutional metrics,
and ranks the results.

## Architecture
```
data_fetcher.py   -> pulls real OHLCV via yfinance (Yahoo Finance, free, no API key)
synthetic_data.py -> regime-switching synthetic data, used only to validate the
                      engine in offline/sandboxed environments
indicators.py      -> SMA, EMA, RSI, MACD, Bollinger, ATR, Donchian, Stochastic, VWAP, ROC
strategies.py       -> 12 strategy logics, all registered in STRATEGY_REGISTRY
backtester.py       -> vectorized engine: next-bar execution (no lookahead bias),
                        commission + slippage costs, equity curve
metrics.py          -> CAGR, Sharpe, Sortino, Max Drawdown, Calmar, Win Rate
main.py             -> orchestrates: fetch -> backtest every strategy x every
                        ticker -> leaderboard.csv + best_strategy_per_ticker.csv
```

## Strategies included (each is independently testable/swappable)
| Strategy | Logic |
|---|---|
| SMA 20/50 Crossover | Classic trend-following crossover |
| EMA 12/26 Crossover | Faster trend-following crossover |
| RSI Mean Reversion | Buy oversold (<30), exit >55 |
| MACD Trend | Long when MACD line > signal line |
| Bollinger Breakout | Long on close above upper band, exit at midline |
| Donchian 20 Breakout | Turtle-style channel breakout |
| Momentum 90d | Long when 90-day rate of change is positive |
| Golden/Death Cross 50/200 | Long-horizon trend regime filter |
| Dual Momentum | Requires short AND long-term momentum to agree |
| ATR Volatility Breakout | Long on close breaking prior close + ATR band |
| Stochastic Reversal | Oscillator-based reversal entries/exits |
| Buy & Hold | Baseline benchmark every strategy must beat |

## How to run with REAL market data (5 years, any tickers)
```bash
pip install -r requirements.txt
python main.py                 # uses yfinance, real data, 5-year lookback
python main.py --years 3       # change lookback window
```
Edit the `UNIVERSE` list at the top of `main.py` to test any tickers you want
(stocks, ETFs — anything on Yahoo Finance).

## Why this is scalable
- **Vectorized backtests** (pandas, no per-tick Python loops except the few
  stateful strategies that need iterative logic) — hundreds of tickers x
  strategies run in seconds to low minutes on a laptop.
- **Parquet caching** in `data_cache/` means you only download each ticker once.
- **Strategy registry pattern** — add a new strategy by writing one function
  and adding one line to `STRATEGY_REGISTRY`; it's automatically included in
  every future run, no other code changes needed.
- **No paid APIs, no vendor lock-in** — yfinance, pandas, numpy, matplotlib are
  all free and open source. Swap in Alpaca, IBKR, or Polygon.io free tiers for
  intraday data if needed later; the strategy/backtester/metrics layers don't
  change.

## Validated results (this run, synthetic 5yr data)
Because this sandboxed environment cannot reach Yahoo Finance's servers, the
attached `leaderboard.csv` was produced with `--synthetic` mode
(regime-switching random-walk data) purely to **prove the engine works
end-to-end** — data ingestion, 12 strategies, 10 symbols, 5 years, cost
modeling, ranking, and charting all executed successfully with zero errors.

**Run this exact same command with real data on any machine with internet
access to get live, tradable results:**
```bash
python main.py
```

## Important notes
- This backtests **historical** logic performance. Past performance does not
  guarantee future results, and this is a research/engineering tool, not
  financial advice.
- Default costs modeled: 5 bps commission + 5 bps slippage per trade side —
  adjust in `backtester.py` to match your broker.
- All strategies here are long-only by default for safety; shorting logic can
  be added the same way (see `ALLOW_SHORT` note in `strategies.py`).

## Extending the system
- **Add a strategy**: write `def my_strategy(df) -> pd.Series` returning 1/0
  (or -1 for short) per day, then add it to `STRATEGY_REGISTRY` in
  `strategies.py`.
- **Add ML-based signals**: train a classifier (scikit-learn, free/open
  source) on the `indicators.py` outputs as features, output 1/0 predictions
  as the signal series — it plugs into the same backtester unmodified.
- **Portfolio-level backtesting**: combine top N (ticker, strategy) pairs from
  `leaderboard.csv` with position sizing/risk parity for a multi-asset
  portfolio simulation.
