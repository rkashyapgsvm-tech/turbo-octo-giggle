#!/usr/bin/env python3
"""Forward test of the ABCD strategy on sessions it was never tuned on.

The parameters are frozen in forward/config.json when the test starts, so later
edits to ABCDConfig defaults do not change the forward test. The strategy code
is fingerprinted too, and the report warns if it has changed since the freeze.

    python scripts/forward_abcd.py init --start 2026-11-30      # once
    python scripts/forward_abcd.py status                       # what to fetch next
    python scripts/forward_abcd.py ingest --symbol NIFTY fyers.json [more.json ...]
    python scripts/forward_abcd.py run                          # ledger + REPORT.md

Candles live in forward/candles/<SYMBOL>.csv and are committed, so every
result can be rebuilt from the repository alone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from dataclasses import asdict, fields
from datetime import date, datetime, time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from abcd import ABCDConfig, load_csv, run_day, summarize  # noqa: E402

FWD = Path(os.environ.get("ABCD_FORWARD_DIR", ROOT / "forward"))  # override for dry runs
CANDLES = FWD / "candles"
CONFIG = FWD / "config.json"
SYMBOLS = ["NIFTY", "SENSEX"]  # FYERS: NSE:NIFTY50-INDEX, BSE:SENSEX-INDEX
# Backtest result the forward test is checked against: the frozen parameters on
# FYERS 5-minute data for both indices (ABCD.md section 8).
IN_SAMPLE = {"period": "2025-12-01 to 2026-11-27 (FYERS)", "trades": 263, "win_rate": 0.376, "avg_r": -0.257,
             "profit_factor": 0.61, "max_drawdown_r": 73.7, "max_losing_streak": 12}
# NIFTY and SENSEX move almost together (backtest R correlation 0.94 for paired
# signals), so an ABCD signal on both, same day and side within PAIR_WINDOW_MIN
# minutes, is one bet. The report counts it as one trade with the average R.
PAIR_WINDOW_MIN = 15
# The same backtest (data/NIFTY_fyers_abcd_trades.csv + SENSEX_...) counted that way:
# 263 index trades are 177 bets (86 pairs, 91 single).
IN_SAMPLE_PAIRED = {"period": "2025-12-01 to 2026-11-27 (FYERS)", "trades": 177, "win_rate": 0.390, "avg_r": -0.248,
                    "profit_factor": 0.62, "max_drawdown_r": 50.28, "max_losing_streak": 8}
SESSION_END = time(15, 30)  # candles at or after this (and before the open) are dropped
MIN_TRADES_FOR_VERDICT = 100


# ----------------------------------------------------------------------------
# frozen config
# ----------------------------------------------------------------------------

def code_fingerprint() -> str:
    h = hashlib.sha256()
    for f in ("abcd/strategy.py", "abcd/config.py"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:16]


def cfg_to_dict(cfg: ABCDConfig) -> dict:
    return {k: v.strftime("%H:%M") if isinstance(v, time) else v for k, v in asdict(cfg).items()}


def cfg_from_dict(d: dict) -> ABCDConfig:
    kw = {}
    for f in fields(ABCDConfig):
        if f.name not in d:
            continue  # a field added after the freeze keeps its default
        v = d[f.name]
        kw[f.name] = time.fromisoformat(v) if isinstance(f.default, time) else v
    return ABCDConfig(**kw)


def load_frozen() -> tuple[ABCDConfig, dict]:
    if not CONFIG.exists():
        sys.exit("forward/config.json not found: run `init` first")
    meta = json.loads(CONFIG.read_text())
    return cfg_from_dict(meta["params"]), meta


# ----------------------------------------------------------------------------
# candles
# ----------------------------------------------------------------------------

def stored(symbol: str) -> pd.DataFrame:
    p = CANDLES / f"{symbol}.csv"
    if not p.exists():
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"],
                            index=pd.DatetimeIndex([], name="timestamp"))
    return load_csv(str(p))


def complete_sessions(df: pd.DataFrame, cfg: ABCDConfig) -> list[date]:
    """Weekday sessions whose candles reach the strategy's exit time."""
    last_needed = (datetime.combine(date.min, cfg.exit_time) - pd.Timedelta(minutes=cfg.bar_minutes)).time()
    out = []
    for d, day in df.groupby(df.index.date):
        if pd.Timestamp(d).dayofweek < 5 and day.index.max().time() >= last_needed:
            out.append(d)
    return out


def cmd_init(args):
    if CONFIG.exists() and not args.force:
        sys.exit("forward/config.json already exists; the test is frozen (use --force to restart it)")
    start = date.fromisoformat(args.start)
    meta = {
        "start": start.isoformat(),
        "frozen_at": datetime.now().isoformat(timespec="seconds"),
        "symbols": SYMBOLS,
        "code_fingerprint": code_fingerprint(),
        "params": cfg_to_dict(ABCDConfig()),
        "in_sample": IN_SAMPLE,
    }
    CANDLES.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"froze ABCD params; forward test starts {start}")


def cmd_ingest(args):
    cfg, meta = load_frozen()
    start = pd.Timestamp(meta["start"])
    sym = args.symbol.upper()
    if sym not in meta["symbols"]:
        sys.exit(f"{sym} is not in the forward test ({', '.join(meta['symbols'])})")
    old = stored(sym)
    new = pd.concat([load_csv(f) for f in args.files])
    tod = new.index.time
    new = new[(new.index >= start) & (tod >= cfg.session_open) & (tod < SESSION_END)]  # drop pre-open bars
    merged = pd.concat([old, new])
    merged = merged[~merged.index.duplicated(keep="last")].sort_index()
    CANDLES.mkdir(parents=True, exist_ok=True)
    out = merged.copy()
    out.index = out.index.strftime("%Y-%m-%dT%H:%M:%S")
    out.index.name = "timestamp"
    out.to_csv(CANDLES / f"{sym}.csv")
    print(f"{sym}: {len(old)} -> {len(merged)} candles "
          f"({merged.index.min()} -> {merged.index.max()})" if len(merged) else f"{sym}: no candles on/after {start.date()}")


def cmd_status(args):
    cfg, meta = load_frozen()
    print(f"forward test start {meta['start']}")
    for s in meta["symbols"]:
        df = stored(s)
        sess = complete_sessions(df, cfg)
        last = sess[-1].isoformat() if sess else "none"
        print(f"{s:10s} complete sessions {len(sess):3d}  last {last}")


# ----------------------------------------------------------------------------
# run + report
# ----------------------------------------------------------------------------

def cmd_run(args):
    cfg, meta = load_frozen()
    start = date.fromisoformat(meta["start"])
    rows, sessions = [], {}
    for s in meta["symbols"]:
        df = stored(s)
        days = [d for d in complete_sessions(df, cfg) if d >= start]
        sessions[s] = len(days)
        for d in days:
            r = run_day(df[df.index.date == d], cfg)
            for t in r.trades:
                rows.append({"symbol": s, **asdict(t)})
    cols = ["symbol", "date", "side", "entry_time", "entry", "stop", "target", "a", "b", "c", "retrace",
            "exit_time", "exit", "reason", "risk", "r_multiple"]
    ledger = pd.DataFrame(rows, columns=cols)
    if not ledger.empty:
        ledger = ledger.sort_values(["entry_time", "symbol"]).reset_index(drop=True)
    num = ledger.select_dtypes("number").columns
    ledger.assign(**{c: ledger[c].round(4) for c in num}).to_csv(FWD / "ledger.csv", index=False)
    report = build_report(ledger, sessions, meta, pair_indices=True)
    (FWD / "REPORT.md").write_text(report)
    print(report)


def combine_pairs(ledger: pd.DataFrame, window_min: int = PAIR_WINDOW_MIN) -> pd.DataFrame:
    """One row per bet: a NIFTY and a SENSEX trade on the same day and side, entered within
    window_min minutes of each other, become one trade with the average of their R."""
    if ledger.empty:
        return ledger.assign(legs=pd.Series(dtype=int))
    t = ledger.assign(et_=pd.to_datetime(ledger["entry_time"])).sort_values(["et_", "symbol"])
    used, rows = set(), []
    recs = list(t.itertuples())
    for i, a in enumerate(recs):
        if a.Index in used:
            continue
        used.add(a.Index)
        mate = next((b for b in recs[i + 1:] if b.Index not in used and b.symbol != a.symbol
                     and b.date == a.date and b.side == a.side
                     and (b.et_ - a.et_).total_seconds() <= window_min * 60), None)
        legs = [a] if mate is None else [a, mate]
        if mate is not None:
            used.add(mate.Index)
        reasons = sorted({x.reason for x in legs})
        rows.append({"symbol": " + ".join(x.symbol for x in legs), "date": a.date, "side": a.side,
                     "entry_time": a.entry_time, "exit_time": max(str(x.exit_time) for x in legs),
                     "reason": "/".join(reasons), "legs": len(legs),
                     "leg_r": " / ".join(f"{x.r_multiple:+.2f}" for x in legs),
                     "r_multiple": sum(x.r_multiple for x in legs) / len(legs)})
    return pd.DataFrame(rows)


def build_report(ledger: pd.DataFrame, sessions: dict, meta: dict, title: str = "ABCD",
                 config_path: str = "forward/config.json", fingerprint: str | None = None,
                 code_files: str = "`abcd/strategy.py` or `abcd/config.py`", pair_indices: bool = False) -> str:
    n_sess = max(sessions.values()) if sessions else 0
    legs = ledger
    ins = meta["in_sample"]
    if pair_indices:
        ledger, ins = combine_pairs(legs), {**ins, **IN_SAMPLE_PAIRED}
    fingerprint = fingerprint or code_fingerprint()
    L = [f"# {title} forward test: {' + '.join(meta['symbols'])}\n",
         f"Frozen parameters from `{config_path}`, applied to sessions from **{meta['start']}** on. "
         f"Backtest reference ({ins['period']}): {ins['trades']} trades, win rate {ins['win_rate']:.0%}, "
         f"avg {ins['avg_r']:+.3f}R per trade.\n"]
    if fingerprint != meta["code_fingerprint"]:
        L.append(f"> **Warning:** {code_files} changed after the freeze. "
                 "Results below use the current code with the frozen parameters, so they may not match what "
                 "the frozen strategy would have done.\n")
    L.append(f"Sessions evaluated: **{n_sess}** "
             f"({', '.join(f'{k} {v}' for k, v in sessions.items())}). Last updated {date.today().isoformat()}.\n")
    if pair_indices:
        L.append(f"A NIFTY and a SENSEX trade on the same day and side, entered within {PAIR_WINDOW_MIN} minutes "
                 "of each other, count as **one trade** with the average of their R: the two indices move almost "
                 "together, so it is one bet. The backtest column is counted the same way "
                 f"({meta['in_sample']['trades']} index trades = {IN_SAMPLE_PAIRED['trades']} trades)."
                 + (f" Forward: {len(legs)} index trades = {len(ledger)} trades.\n" if not legs.empty else "\n"))
    if ledger.empty:
        L.append("No trades yet.\n")
        return "\n".join(L)

    r = ledger["r_multiple"]
    s = summarize(ledger)
    n = len(r)
    se = r.std(ddof=1) / math.sqrt(n) if n > 1 else float("nan")
    lo, hi = r.mean() - 1.96 * se, r.mean() + 1.96 * se
    L += ["## Results\n",
          "| | Forward | Backtest |", "|---|---|---|",
          f"| Trades | {n} | {ins['trades']} |",
          f"| Win rate | {s['win_rate']:.1%} | {ins['win_rate']:.1%} |",
          f"| Avg R per trade | {s['avg_r']:+.3f} | {ins['avg_r']:+.3f} |",
          f"| 95% range for avg R | {lo:+.3f} to {hi:+.3f} | |",
          f"| Total R | {s['total_r']:+.2f} | |",
          f"| Profit factor | {s['profit_factor']} | {ins.get('profit_factor', '')} |",
          f"| Max drawdown | {s['max_drawdown_r']}R | {ins.get('max_drawdown_r', '')}R |",
          f"| Max losing streak | {s['max_losing_streak']} | {ins.get('max_losing_streak', '')} |", ""]
    L.append("## Verdict so far\n")
    if n < MIN_TRADES_FOR_VERDICT:
        L.append(f"Too early: {n} of {MIN_TRADES_FOR_VERDICT} trades. Don't change parameters or draw "
                 f"conclusions yet.\n")
    elif hi < 0:
        L.append("The edge is gone: the whole 95% range for avg R is below zero.\n")
    elif lo > 0:
        L.append("Positive so far: the whole 95% range for avg R is above zero.\n")
    elif lo <= ins["avg_r"] <= hi:
        L.append("Not clearly different from the backtest, and zero is also inside the range: no edge shown.\n")
    elif lo > ins["avg_r"]:
        L.append("Better than the backtest, but not clearly different from zero.\n")
    else:
        L.append("Worse than the backtest, and not clearly different from zero.\n")

    by = legs.groupby("symbol")["r_multiple"].agg(trades="count", total_r="sum", avg_r="mean")
    by["win_rate"] = legs.groupby("symbol")["r_multiple"].apply(lambda x: (x > 0).mean())
    L += ["## By index\n" if pair_indices else "## By stock\n"]
    if pair_indices:
        L.append("Each index's own trades, before pairing.\n")
    L += [f"| {'Index' if pair_indices else 'Stock'} | Trades | Win rate | Avg R | Total R |", "|---|---|---|---|---|"]
    for sym, row in by.iterrows():
        L.append(f"| {sym} | {int(row.trades)} | {row.win_rate:.0%} | {row.avg_r:+.2f} | {row.total_r:+.2f} |")
    side = ledger.groupby("side")["r_multiple"].agg(["count", "sum"])
    L += ["", "## By side\n", "| Side | Trades | Total R |", "|---|---|---|"]
    for k, row in side.iterrows():
        L.append(f"| {'Long' if k == 1 else 'Short'} | {int(row['count'])} | {row['sum']:+.2f} |")
    L += ["", f"Exits: {', '.join(f'{k} {v}' for k, v in s['exits'].items())}.", "",
          "## Last 10 trades\n"]
    if pair_indices:
        L += ["| Entry | Index | Side | Exit | R per index | R |", "|---|---|---|---|---|---|"]
        for _, t in ledger.tail(10).iloc[::-1].iterrows():
            L.append(f"| {pd.Timestamp(t.entry_time):%Y-%m-%d %H:%M} | {t.symbol} | {'L' if t.side == 1 else 'S'} | "
                     f"{t.reason} | {t.leg_r} | {t.r_multiple:+.2f} |")
        return "\n".join(L) + "\n"
    L += ["| Entry | Stock | Side | Entry px | Exit px | Exit | R |", "|---|---|---|---|---|---|---|"]
    for _, t in ledger.tail(10).iloc[::-1].iterrows():
        L.append(f"| {pd.Timestamp(t.entry_time):%Y-%m-%d %H:%M} | {t.symbol} | {'L' if t.side == 1 else 'S'} | "
                 f"{t.entry:.2f} | {t.exit:.2f} | {t.reason} | {t.r_multiple:+.2f} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--start", required=True, help="first session of the forward test (YYYY-MM-DD)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("ingest")
    p.add_argument("--symbol", required=True)
    p.add_argument("files", nargs="+", help="FYERS get_chart_data or Groww candle JSON (as saved by the fetch tool), or CSV")
    p.set_defaults(fn=cmd_ingest)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("run").set_defaults(fn=cmd_run)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
