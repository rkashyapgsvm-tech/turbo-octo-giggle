#!/usr/bin/env python3
"""Forward test of the Confirmed ORB on NIFTY and SENSEX, alongside the ABCD one.

It reads the same candles as the ABCD forward test (forward/candles/<SYMBOL>.csv,
added with `forward_abcd.py ingest`), so one fetch feeds both. Its own frozen
parameters, ledger and report live in forward_orb/.

The ORB's day filter needs the daily ATR from the sessions before each day, so
`init` also stores daily OHLC for the sessions just before the start
(forward_orb/daily_seed.csv), taken from the backtest data.

    python scripts/forward_orb.py init --start 2026-11-30 \\
        --seed NIFTY=data/NIFTY_fyers_5m.json --seed SENSEX=data/SENSEX_fyers_5m.json   # once
    python scripts/forward_orb.py run                                                     # ledger + REPORT.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import asdict, fields, replace
from datetime import date, datetime, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import forward_abcd as fa  # noqa: E402  (shared candles, session checks, report)
from orb import ORBConfig  # noqa: E402
from orb.backtest import load_csv  # noqa: E402
from orb.strategy import daily_context, run_day  # noqa: E402

OUT = Path(os.environ.get("ORB_FORWARD_DIR", ROOT / "forward_orb"))
CONFIG = OUT / "config.json"
SEED = OUT / "daily_seed.csv"
SEED_SESSIONS = 20  # enough for the 14-day ATR
SYMBOLS = ["NIFTY", "SENSEX"]
# FYERS index volume is not comparable bar to bar, and with the volume filter on the
# ORB took 3 NIFTY trades in a year. The forward test runs with it off (STRATEGY.md).
FORWARD_CFG = replace(ORBConfig(), min_volume_mult=0.0)
# The frozen parameters on FYERS 5-minute data for both indices, 1 Dec 2025 - 27 Nov 2026.
IN_SAMPLE = {"period": "2025-12-01 to 2026-11-27 (FYERS)", "trades": 298, "win_rate": 0.211, "avg_r": -0.965,
             "profit_factor": 0.24, "max_drawdown_r": 287.5, "max_losing_streak": 35}


def code_fingerprint() -> str:
    h = hashlib.sha256()
    for f in ("orb/strategy.py", "orb/config.py"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:16]


def cfg_to_dict(cfg: ORBConfig) -> dict:
    return {k: v.strftime("%H:%M") if isinstance(v, time) else v for k, v in asdict(cfg).items()}


def cfg_from_dict(d: dict) -> ORBConfig:
    kw = {}
    for f in fields(ORBConfig):
        if f.name in d:
            v = d[f.name]
            kw[f.name] = time.fromisoformat(v) if isinstance(f.default, time) else v
    return ORBConfig(**kw)


def load_frozen() -> tuple[ORBConfig, dict]:
    if not CONFIG.exists():
        sys.exit("forward_orb/config.json not found: run `init` first")
    meta = json.loads(CONFIG.read_text())
    return cfg_from_dict(meta["params"]), meta


def cmd_init(args):
    if CONFIG.exists() and not args.force:
        sys.exit("forward_orb/config.json already exists; the test is frozen (use --force to restart it)")
    start = date.fromisoformat(args.start)
    rows = []
    for item in args.seed:
        sym, path = item.split("=", 1)
        df = load_csv(path)
        tod = df.index.time
        df = df[(df.index.date < start) & (tod >= FORWARD_CFG.session_open) & (tod < fa.SESSION_END)]
        daily = df.groupby(df.index.date).agg(open=("open", "first"), high=("high", "max"),
                                              low=("low", "min"), close=("close", "last"))
        daily = daily[[pd.Timestamp(d).dayofweek < 5 for d in daily.index]].tail(SEED_SESSIONS)
        if len(daily) < FORWARD_CFG.atr_period:
            sys.exit(f"{sym}: only {len(daily)} sessions before {start} in {path}")
        for d, r in daily.iterrows():
            rows.append({"symbol": sym.upper(), "date": d.isoformat(), **r.to_dict()})
    missing = set(SYMBOLS) - {r["symbol"] for r in rows}
    if missing:
        sys.exit(f"no --seed for {', '.join(sorted(missing))}")
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(SEED, index=False)
    meta = {"start": start.isoformat(), "frozen_at": datetime.now().isoformat(timespec="seconds"),
            "symbols": SYMBOLS, "candles": "forward/candles", "code_fingerprint": code_fingerprint(),
            "params": cfg_to_dict(FORWARD_CFG), "in_sample": IN_SAMPLE}
    CONFIG.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"froze ORB params; forward test starts {start}; seeded {len(rows)} daily bars")


def context(symbol: str, df: pd.DataFrame, cfg: ORBConfig) -> pd.DataFrame:
    """Daily ATR and previous close, using the seed sessions before the forward data."""
    seed = pd.read_csv(SEED)
    seed = seed[seed["symbol"] == symbol]
    bars = pd.DataFrame(seed[["open", "high", "low", "close"]].to_numpy(), columns=["open", "high", "low", "close"],
                        index=pd.DatetimeIndex([datetime.combine(date.fromisoformat(d), cfg.session_open)
                                                for d in seed["date"]]))
    bars = bars[bars.index < (df.index.min() if len(df) else pd.Timestamp.max)]
    return daily_context(pd.concat([bars, df[["open", "high", "low", "close"]]]).sort_index(), cfg)


def cmd_run(args):
    cfg, meta = load_frozen()
    start = date.fromisoformat(meta["start"])
    rows, sessions = [], {}
    for s in meta["symbols"]:
        df = fa.stored(s)
        days = [d for d in fa.complete_sessions(df, cfg) if d >= start]
        sessions[s] = len(days)
        ctx = context(s, df, cfg) if len(df) else None
        for d in days:
            atr = ctx.at[d, "atr"] if d in ctx.index else np.nan
            pc = ctx.at[d, "prev_close"] if d in ctx.index else np.nan
            r = run_day(df[df.index.date == d], cfg, atr=atr, prev_close=pc)
            for t in r.trades:
                rows.append({"symbol": s, **asdict(t)})
    cols = ["symbol", "date", "side", "entry_time", "entry", "stop", "target",
            "exit_time", "exit", "reason", "risk", "r_multiple"]
    ledger = pd.DataFrame(rows, columns=cols)
    if not ledger.empty:
        ledger = ledger.sort_values(["entry_time", "symbol"]).reset_index(drop=True)
    num = ledger.select_dtypes("number").columns
    ledger.assign(**{c: ledger[c].round(4) for c in num}).to_csv(OUT / "ledger.csv", index=False)
    report = fa.build_report(ledger, sessions, meta, title="Confirmed ORB", config_path="forward_orb/config.json",
                             fingerprint=code_fingerprint(), code_files="`orb/strategy.py` or `orb/config.py`")
    (OUT / "REPORT.md").write_text(report)
    print(report)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--start", required=True, help="first session of the forward test (YYYY-MM-DD)")
    p.add_argument("--seed", action="append", default=[], metavar="SYMBOL=FILE",
                   help="candles from before the start, for the daily ATR (one per symbol)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)
    sub.add_parser("run").set_defaults(fn=cmd_run)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
