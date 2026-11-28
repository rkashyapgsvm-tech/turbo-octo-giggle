#!/usr/bin/env python3
"""Forward test of the frozen Gap-Down Hold rules on sessions after the
freeze date. Reads forward/data/<SYM>_5m.csv (+ _1m.csv for fills) and
writes forward/RESULTS.md and forward/trades.csv.

    python scripts/forward_test.py
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gapdown import backtest  # noqa: E402
from gapdown.frozen import FROZEN, FROZEN_ON  # noqa: E402
from orb import load_csv  # noqa: E402

SYMBOLS = ["NIFTY50", "SENSEX", "BANKNIFTY"]
DATA = ROOT / "forward" / "data"


def main() -> None:
    all_trades, rows, coverage = [], [], []
    for sym in SYMBOLS:
        p5, p1 = DATA / f"{sym}_5m.csv", DATA / f"{sym}_1m.csv"
        if not p5.exists():
            coverage.append(f"| {sym} | no data | | |")
            continue
        df = load_csv(p5)
        fine = load_csv(p1) if p1.exists() else None
        days, trades = backtest(df, FROZEN, fine)
        days = days[pd.to_datetime(days["date"]).dt.date > FROZEN_ON]
        if not trades.empty:
            trades = trades[pd.to_datetime(trades["date"]).dt.date > FROZEN_ON].copy()
            trades.insert(0, "symbol", sym)
            all_trades.append(trades)
        fine_days = set(fine.index.date) if fine is not None else set()
        missing_1m = sorted(d for d in days["date"] if d not in fine_days)
        coverage.append(f"| {sym} | {len(days)} | {days['date'].min() if len(days) else '-'} → "
                        f"{days['date'].max() if len(days) else '-'} | {len(missing_1m)} |")
        rows.append((sym, trades if not trades.empty else pd.DataFrame(columns=["pct", "setup"])))

    trades = pd.concat(all_trades) if all_trades else pd.DataFrame()
    out = ROOT / "forward"
    out.mkdir(exist_ok=True)
    if not trades.empty:
        cols = ["symbol", "date", "setup", "gap_pct", "entry_time", "entry", "stop", "exit_time", "exit", "reason", "pct"]
        trades[cols].round({"gap_pct": 5, "entry": 2, "stop": 2, "exit": 2, "pct": 4}).to_csv(out / "trades.csv", index=False)

    def line(name, t):
        if t is None or len(t) == 0:
            return f"| {name} | 0 | – | – | – | – |"
        p = t["pct"]
        eq = p.cumsum()
        dd = (eq.cummax().clip(lower=0) - eq).max()
        return f"| {name} | {len(p)} | {(p > 0).mean():.0%} | {p.sum():+.2f} % | {p.mean():+.3f} % | {dd:.2f} % |"

    md = [f"# Gap-Down Hold — forward test",
          "",
          f"Frozen rules (`gapdown/frozen.py`), sessions **after {FROZEN_ON:%d %b %Y}** only. "
          "5-min signals, 1-min fills where available, 0.03 % cost per side. "
          f"Updated {datetime.now():%Y-%m-%d %H:%M}.",
          "",
          "| Index | Trades | Win rate | Total | Avg/trade | Max drawdown |",
          "|---|---|---|---|---|---|"]
    md += [line(s, t) for s, t in rows]
    md.append(line("**All**", trades if not trades.empty else None))
    md += ["", "By setup:", "", "| Setup | Trades | Win rate | Total | Avg/trade | Max drawdown |", "|---|---|---|---|---|---|"]
    for setup in ("gap_down", "gap_up"):
        md.append(line(setup, trades[trades["setup"] == setup] if not trades.empty else None))
    md += ["", "Baseline before the freeze (28 Sep – 27 Nov, 09:18-close entry, filled gaps skipped): Nifty +1.94 % (20 trades), "
           "Sensex −0.61 % (16), Bank Nifty −3.82 % (17).",
           "", "Data coverage since the freeze:", "", "| Index | Sessions | Range | Sessions missing 1-min |", "|---|---|---|---|"]
    md += coverage
    md += ["", "Every trade: `forward/trades.csv`."]
    (out / "RESULTS.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
