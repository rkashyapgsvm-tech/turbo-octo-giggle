#!/usr/bin/env python3
"""Backtest the ABCD continuation strategy on intraday candles.

    python scripts/backtest_abcd.py data/RELIANCE_5m.csv --compare
    python scripts/backtest_abcd.py data/NIFTY_5m.json --entry b_break
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from abcd import ABCDConfig, backtest, load_csv, summarize, unfiltered_config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--compare", action="store_true", help="also run without the VWAP/volume/RR filters")
    ap.add_argument("--entry", choices=["c_confirm", "b_break"], default=None)
    ap.add_argument("--cd-ratio", type=float, default=None, help="D = C + ratio * AB (default 1.0)")
    ap.add_argument("--min-rr", type=float, default=None)
    ap.add_argument("--trades-out", help="write trades to this CSV")
    args = ap.parse_args()

    cfg = ABCDConfig()
    if args.entry:
        cfg = replace(cfg, entry_mode=args.entry)
    if args.cd_ratio is not None:
        cfg = replace(cfg, cd_ab_ratio=args.cd_ratio)
    if args.min_rr is not None:
        cfg = replace(cfg, min_rr=args.min_rr)

    for path in args.csv:
        df = load_csv(path)
        print(f"\n=== {Path(path).name}: {df.index[0].date()} -> {df.index[-1].date()} ===")
        days, trades, events = backtest(df, cfg)
        report = {"abcd": summarize(trades, days)}
        if not events.empty:
            report["setups"] = int((events["event"] == "setup").sum())
            f = events[events["event"] == "filtered"]
            report["rejected_by_filter"] = f["why"].value_counts().to_dict() if not f.empty else {}
        if args.compare:
            _, loose, _ = backtest(df, unfiltered_config(cfg))
            report["abcd_unfiltered"] = summarize(loose)
        print(json.dumps(report, indent=2, default=str))
        if args.trades_out and not trades.empty:
            trades.to_csv(args.trades_out, index=False)


if __name__ == "__main__":
    main()
