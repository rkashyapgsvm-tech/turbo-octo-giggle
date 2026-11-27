#!/usr/bin/env python3
"""Merge a Groww candle export (the JSON the Groww MCP tool returns) into
forward/data/<SYMBOL>_<5m|1m>.csv, de-duplicated by timestamp.

    python scripts/forward_ingest.py NIFTY50 groww_result.txt [more.txt ...]
The interval is read from the candles themselves.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "forward" / "data"


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sym = sys.argv[1].upper()
    ROOT.mkdir(parents=True, exist_ok=True)
    for path in sys.argv[2:]:
        raw = json.load(open(path))
        raw = raw.get("result", raw) if isinstance(raw, dict) else raw
        candles = pd.DataFrame(raw["candles"] if isinstance(raw, dict) else raw)
        if candles.empty:
            print(f"{path}: no candles"); continue
        ts = pd.to_datetime(candles["timestamp"])
        step = int(ts.diff().dropna().dt.total_seconds().div(60).mode().iloc[0])
        if step not in (1, 5):
            sys.exit(f"{path}: {step}-minute candles; expected 1 or 5")
        out = ROOT / f"{sym}_{step}m.csv"
        cols = ["timestamp", "open", "high", "low", "close", "volume"]
        new = candles[cols]
        if out.exists():
            new = pd.concat([pd.read_csv(out), new])
        new = new.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
        new.to_csv(out, index=False)
        days = new["timestamp"].str[:10]
        print(f"{out.name}: {len(new)} candles, {days.nunique()} sessions, {days.min()} -> {days.max()}")


if __name__ == "__main__":
    main()
