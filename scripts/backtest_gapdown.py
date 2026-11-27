#!/usr/bin/env python3
"""Backtest the Gap-Down Hold strategy.

    python scripts/backtest_gapdown.py data/NIFTY_5m.csv data/SENSEX_5m.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gapdown import GapDownConfig, backtest  # noqa: E402
from gapdown.strategy import summarize  # noqa: E402
from orb import load_csv  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--min-gap", type=float, help="minimum gap down, in %% (default 0: any gap down)")
    ap.add_argument("--confirm-minutes", type=int, help="minutes to wait before shorting (default 0: at the open)")
    ap.add_argument("--entry", choices=["retrace", "open", "break_low"])
    ap.add_argument("--retrace", type=float, help="for --entry retrace: fraction of the gap to wait for (default 0.5)")
    ap.add_argument("--deadline", help="latest entry time HH:MM for retrace / break_low (default 11:00)")
    ap.add_argument("--stop", choices=["swing_high", "prev_close", "pct", "range_high", "none"])
    ap.add_argument("--swing-bars", type=int, help="bars on each side of a swing high (default 2)")
    ap.add_argument("--stop-pct", type=float, help="stop distance for --stop pct, in %%")
    ap.add_argument("--fine", nargs="+", help="1-min CSVs, one per input CSV in the same order, "
                    "to resolve bars where both the entry and the stop were touched")
    ap.add_argument("--trades", action="store_true", help="print every trade")
    args = ap.parse_args()

    cfg = GapDownConfig()
    if args.min_gap is not None:
        cfg = replace(cfg, min_gap_pct=args.min_gap / 100)
    if args.confirm_minutes is not None:
        cfg = replace(cfg, confirm_minutes=args.confirm_minutes)
    if args.entry:
        cfg = replace(cfg, entry=args.entry)
    if args.retrace is not None:
        cfg = replace(cfg, retrace_frac=args.retrace)
    if args.deadline:
        hh, mm = map(int, args.deadline.split(":"))
        cfg = replace(cfg, entry_deadline=time(hh, mm))
    if args.stop:
        cfg = replace(cfg, stop=args.stop)
    if args.swing_bars is not None:
        cfg = replace(cfg, swing_bars=args.swing_bars)
    if args.stop_pct is not None:
        cfg = replace(cfg, stop_pct=args.stop_pct / 100)

    fines = args.fine or [None] * len(args.csv)
    for path, fine_path in zip(args.csv, fines):
        df = load_csv(path)
        days, trades = backtest(df, cfg, load_csv(fine_path) if fine_path else None)
        print(f"\n=== {Path(path).name}: {df.index[0].date()} -> {df.index[-1].date()} ===")
        rep = summarize(trades, days)
        rep["day_status"] = days["status"].value_counts().to_dict()
        print(json.dumps(rep, indent=2, default=str))
        if args.trades and not trades.empty:
            cols = ["date", "setup", "gap_pct", "entry_time", "entry", "stop", "swing_time", "exit_time", "exit", "reason", "pct", "r_multiple"]
            print(trades[cols].round({"gap_pct": 4, "pct": 3, "r_multiple": 2, "stop": 2}).to_string(index=False))


if __name__ == "__main__":
    main()
