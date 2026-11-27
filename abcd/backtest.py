"""Run the ABCD continuation strategy over many sessions."""

from __future__ import annotations

from dataclasses import asdict

import pandas as pd

from orb.backtest import load_csv, summarize  # same data format and report

from .config import ABCDConfig
from .strategy import run_day

__all__ = ["backtest", "load_csv", "summarize"]


def backtest(df: pd.DataFrame, cfg: ABCDConfig | None = None):
    cfg = cfg or ABCDConfig()
    days, trades, events = [], [], []
    for _, day in df.groupby(df.index.date):
        r = run_day(day, cfg)
        days.append({"date": r.date, "status": r.status, "pivots": len(r.pivots)})
        trades += [asdict(t) for t in r.trades]
        events += r.events
    return pd.DataFrame(days), pd.DataFrame(trades), pd.DataFrame(events)
