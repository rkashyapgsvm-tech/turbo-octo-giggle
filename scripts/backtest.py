#!/usr/bin/env python3
"""Backtest the Confirmed ORB on a CSV of intraday candles.

    python scripts/backtest.py data/RELIANCE_5m.csv --compare
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orb import ORBConfig, backtest, load_csv, naive_config, summarize  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--compare", action="store_true", help="also run a plain, unfiltered ORB")
    ap.add_argument("--hold-bars", type=int, default=None)
    ap.add_argument("--target-r", type=float, default=None)
    ap.add_argument("--no-gap-down-hold", action="store_true",
                    help="manage gap-down shorts normally instead of holding till the time exit")
    ap.add_argument("--trades-out", help="write confirmed-ORB trades to this CSV")
    args = ap.parse_args()

    cfg = ORBConfig()
    if args.hold_bars is not None:
        cfg = replace(cfg, hold_bars=args.hold_bars)
    if args.target_r is not None:
        cfg = replace(cfg, target_r=args.target_r)

    if args.no_gap_down_hold:
        cfg = replace(cfg, gap_down_hold=False)

    for path in args.csv:
        df = load_csv(path)
        print(f"\n=== {Path(path).name}: {df.index[0].date()} -> {df.index[-1].date()} ===")
        days, trades, events = backtest(df, cfg)
        report = {"confirmed_orb": summarize(trades, days)}
        report["day_status"] = days["status"].value_counts().to_dict()
        if not events.empty:
            report["fakeouts_skipped"] = int((events["event"] == "fakeout").sum())
            f = events[events["event"] == "filtered"]
            report["candles_rejected_by_filter"] = f["why"].value_counts().to_dict() if not f.empty else {}
        if args.compare:
            _, ntrades, _ = backtest(df, naive_config(cfg))
            report["plain_orb"] = summarize(ntrades)
        print(json.dumps(report, indent=2, default=str))
        if args.trades_out and not trades.empty:
            trades.to_csv(args.trades_out, index=False)


if __name__ == "__main__":
    main()
