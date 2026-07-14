"""
market_agent.py
The "agent" itself. Designed to be invoked on a schedule (every N minutes)
by an external, always-on scheduler (GitHub Actions cron - see
.github/workflows/market_scan.yml - or a plain cron job / Windows Task
Scheduler on any machine you leave running). Each invocation:

  1. Checks which markets (US / India) are currently open.
  2. If none are open, exits immediately (no wasted API calls / no spam).
  3. Pulls latest data for every ticker in the open market(s).
  4. Runs all 12 strategies from strategies.py on each ticker.
  5. Flags "fresh opportunities" = signals that flipped from 0->1 (or 1->0)
     in the MOST RECENT bar, i.e. things that just happened - not stale
     signals that have been active for weeks.
  6. Ranks fresh opportunities by strategy's historical Sharpe on that ticker
     (computed from the same 5yr backtest engine) so you see the highest
     conviction setups first.
  7. Writes a timestamped report (markdown) and sends it via email/Telegram.

This script itself does NOT loop forever - continuous operation comes from
the external scheduler re-invoking it, which is the reliable, free, and
crash-proof way to do 24/7 unattended monitoring (a long-running `while True`
process on a laptop dies the moment the laptop sleeps or loses power; a
cron-triggered script does not have that failure mode).
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
from config import MARKETS, UNIVERSE, any_market_open, market_status
from strategies import STRATEGY_REGISTRY
from backtester import run_backtest
from metrics import summarize
from notifier import notify_all


def scan_market(market: str, use_synthetic: bool = False) -> pd.DataFrame:
    tickers = UNIVERSE[market]

    if use_synthetic:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
        from synthetic_data import generate_universe
        data = generate_universe(tickers, years=5)
    else:
        from data_fetcher import fetch_universe
        data = fetch_universe(tickers, years=5)

    opportunities = []
    for ticker, df in data.items():
        if len(df) < 260:
            continue
        for strat_name, strat_fn in STRATEGY_REGISTRY.items():
            if strat_name == "Buy_and_Hold":
                continue  # not an "opportunity", it's the baseline
            try:
                signal = strat_fn(df)
                # Fresh flip check: did the signal change on the LAST bar vs the one before?
                if len(signal) < 2:
                    continue
                today, yesterday = signal.iloc[-1], signal.iloc[-2]
                if today == yesterday:
                    continue  # no fresh event, skip

                event = "NEW LONG ENTRY" if today == 1 else "EXIT / GO FLAT"
                result = run_backtest(df, signal)
                m = summarize(result["equity_curve"], result["returns"], result["trades"])

                opportunities.append({
                    "Market": market,
                    "Ticker": ticker,
                    "Strategy": strat_name,
                    "Event": event,
                    "LastClose": round(df["Close"].iloc[-1], 2),
                    "HistoricalSharpe": m["Sharpe"],
                    "HistoricalCAGR_%": m["CAGR"],
                    "HistoricalMaxDD_%": m["MaxDrawdown_%"],
                })
            except Exception as e:
                print(f"[ERROR] {ticker}/{strat_name}: {e}")

    df_out = pd.DataFrame(opportunities)
    if not df_out.empty:
        df_out = df_out.sort_values("HistoricalSharpe", ascending=False).reset_index(drop=True)
    return df_out


def format_report(all_opportunities: pd.DataFrame, open_markets: list) -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"# Market Opportunity Scan - {ts}",
        f"Open markets checked: {', '.join(open_markets) if open_markets else 'NONE (markets closed)'}",
        "",
    ]
    if all_opportunities.empty:
        lines.append("No fresh signal flips detected this scan. No action needed.")
    else:
        lines.append(f"**{len(all_opportunities)} fresh opportunities detected** (ranked by historical Sharpe):\n")
        for _, r in all_opportunities.head(15).iterrows():
            lines.append(
                f"- **{r['Ticker']}** ({r['Market']}) — {r['Event']} via *{r['Strategy']}* "
                f"@ {r['LastClose']} | Sharpe(5y)={r['HistoricalSharpe']} "
                f"CAGR(5y)={r['HistoricalCAGR_%']}% MaxDD(5y)={r['HistoricalMaxDD_%']}%"
            )
    lines.append("\n---\n_Automated scan. Not financial advice. Verify before acting._")
    return "\n".join(lines)


def run_agent(use_synthetic: bool = False):
    open_markets = any_market_open() if not use_synthetic else ["US", "INDIA"]

    if not open_markets:
        print(f"[{datetime.now()}] No markets open. Exiting without scanning.")
        return

    all_results = []
    for market in open_markets:
        print(f"[{datetime.now()}] Scanning {market}...")
        res = scan_market(market, use_synthetic=use_synthetic)
        if not res.empty:
            all_results.append(res)

    combined = pd.concat(all_results, ignore_index=True) if all_results else pd.DataFrame()
    report = format_report(combined, open_markets)

    out_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(out_dir, exist_ok=True)
    fname = os.path.join(out_dir, f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
    with open(fname, "w") as f:
        f.write(report)

    print(report)
    notify_all("Market Opportunity Scan", report)


if __name__ == "__main__":
    synthetic = "--synthetic" in sys.argv
    run_agent(use_synthetic=synthetic)
