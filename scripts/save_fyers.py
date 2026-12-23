#!/usr/bin/env python3
"""Save FYERS get_chart_data responses that came back inline in a Claude Code session.

When the FYERS connector returns candles inline (not as a saved file), they are only
in the session transcript. This finds every response there whose first candle is after
the last stored candle in forward/candles/<SYMBOL>.csv, works out the symbol from the
price level (NIFTY ~20k-30k, SENSEX ~65k-100k), and writes each one, byte for byte as
returned, to OUT_DIR/fyers_<SYMBOL>_<first-date>.json. It prints the paths to ingest:

    python scripts/save_fyers.py OUT_DIR [TRANSCRIPT.jsonl]

The transcript defaults to the newest one for this project under ~/.claude/projects/.
Nothing is changed in the repository.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IST = timezone(timedelta(hours=5, minutes=30))
RANGES = {"NIFTY": (20_000, 30_000), "SENSEX": (65_000, 100_000)}
PATTERN = re.compile(r'\{\\?"s\\?":\\?"ok\\?",\\?"candles\\?":\[\[\d{10}.*?\]\]\}')


def last_stored(symbol: str) -> datetime | None:
    p = ROOT / "forward" / "candles" / f"{symbol}.csv"
    if not p.exists():
        return None
    last = p.read_text().strip().splitlines()[-1].split(",")[0]
    return datetime.fromisoformat(last).replace(tzinfo=IST) if last != "timestamp" else None


def symbol_for(price: float) -> str | None:
    return next((s for s, (lo, hi) in RANGES.items() if lo <= price <= hi), None)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    if len(sys.argv) > 2:
        transcript = Path(sys.argv[2])
    else:
        project = Path.home() / ".claude" / "projects" / ("-" + str(ROOT).strip("/").replace("/", "-"))
        files = sorted(project.glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
        if not files:
            sys.exit(f"no transcript found in {project}")
        transcript = files[-1]

    found: dict[str, str] = {}
    for line in transcript.open():
        if '"candles' not in line:
            continue
        for m in PATTERN.finditer(line):
            found.setdefault(m.group(0).replace('\\"', '"'), "")
    out.mkdir(parents=True, exist_ok=True)
    saved = 0
    for raw in found:
        try:
            candles = json.loads(raw)["candles"]
        except (json.JSONDecodeError, KeyError):
            continue
        if not candles:
            continue
        sym = symbol_for(candles[0][1])
        first = datetime.fromtimestamp(candles[0][0], IST)
        stored = last_stored(sym) if sym else None
        if sym is None or (stored is not None and first <= stored):
            continue
        path = out / f"fyers_{sym}_{first:%Y-%m-%d}_{candles[-1][0]}.json"
        path.write_text(raw)
        print(f"{sym} {path} ({len(candles)} candles from {first:%Y-%m-%d %H:%M}, open {candles[0][1]})")
        saved += 1
    if not saved:
        print("no new FYERS responses found")


if __name__ == "__main__":
    main()
