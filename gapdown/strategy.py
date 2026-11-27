"""Gap-Down Hold: on a day that opens below the prior close, go short and
hold till 15:15. Separate from the Confirmed ORB (see GAPDOWN.md).

Input: intraday candles with a DatetimeIndex (exchange-local candle START
time) and columns open, high, low, close, volume — same as orb.load_csv.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, time, timedelta

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class GapDownConfig:
    session_open: time = time(9, 15)
    bar_minutes: int = 5
    exit_time: time = time(15, 15)  # flat by this time

    min_gap_pct: float = 0.0  # 0 = any open below the prior close
    max_gap_pct: float | None = None  # skip gaps bigger than this (None = no cap)

    # Entry: 0 = short at the 09:15 open (default). >0 = wait that many
    # minutes, then short at the next bar's open if the gap is still open.
    confirm_minutes: int = 0
    require_red_confirm: bool = False  # also need confirm-window close < day open

    # Stop: "prev_close" = the gap fills (default), "pct" = stop_pct above
    #       entry, "range_high" = high of the confirm window (needs
    #       confirm_minutes > 0, since it is unknown at the open), "none".
    stop: str = "prev_close"
    stop_buffer_pct: float = 0.0005
    stop_pct: float = 0.005

    cost_pct_per_side: float = 0.0003


@dataclass
class Trade:
    date: object
    entry_time: datetime
    entry: float
    stop: float
    gap_pct: float
    exit_time: datetime | None = None
    exit: float | None = None
    reason: str = ""
    risk: float = 0.0
    points: float = 0.0  # net of costs, per unit
    pct: float = 0.0  # net of costs, % of entry
    r_multiple: float = np.nan  # net of costs; NaN when stop="none"


@dataclass
class DayResult:
    date: object
    status: str
    gap_pct: float = np.nan
    trades: list[Trade] = field(default_factory=list)


def run_day(day: pd.DataFrame, cfg: GapDownConfig, prev_close: float) -> DayResult:
    day = day.sort_index()
    d = day.index[0].date()
    if not np.isfinite(prev_close) or prev_close <= 0:
        return DayResult(d, "skipped:no_prev_close")
    day_open = float(day["open"].iloc[0])
    gap = day_open / prev_close - 1
    res = DayResult(d, "no_gap", gap_pct=gap)
    if gap >= 0 or gap > -cfg.min_gap_pct:
        return res
    if cfg.max_gap_pct is not None and gap < -cfg.max_gap_pct:
        res.status = "skipped:gap_too_large"
        return res

    bar = timedelta(minutes=cfg.bar_minutes)
    start = datetime.combine(d, cfg.session_open) + timedelta(minutes=cfg.confirm_minutes)
    exit_at = datetime.combine(d, cfg.exit_time)
    window = day[day.index < start]
    after = day[day.index >= start]
    if after.empty or after.index[0] + bar > exit_at:
        res.status = "skipped:incomplete_session"
        return res

    if cfg.confirm_minutes > 0:
        last = float(window["close"].iloc[-1])
        if last >= prev_close:
            res.status = "skipped:gap_filled"
            return res
        if cfg.require_red_confirm and last >= day_open:
            res.status = "skipped:no_follow_through"
            return res

    entry = float(after["open"].iloc[0])
    if cfg.stop == "range_high":
        if cfg.confirm_minutes <= 0:
            raise ValueError("stop='range_high' needs confirm_minutes > 0 (it is unknown at the open)")
        stop = float(window["high"].max()) * (1 + cfg.stop_buffer_pct)
    elif cfg.stop == "prev_close":
        stop = prev_close * (1 + cfg.stop_buffer_pct)
    elif cfg.stop == "pct":
        stop = entry * (1 + cfg.stop_pct)
    elif cfg.stop == "none":
        stop = np.inf
    else:
        raise ValueError(f"unknown stop {cfg.stop!r}")
    if entry >= stop:
        res.status = "skipped:entry_above_stop"
        return res

    tr = Trade(date=d, entry_time=after.index[0], entry=entry, stop=stop, gap_pct=gap,
               risk=stop - entry if np.isfinite(stop) else np.nan)
    for ts, row in after.iterrows():
        if row["high"] >= stop:
            _close(tr, ts, max(row["open"], stop), "stop", cfg)
            break
        if ts + bar >= exit_at:
            _close(tr, ts, row["close"], "time", cfg)
            break
    else:
        _close(tr, after.index[-1], after["close"].iloc[-1], "end_of_data", cfg)
    res.trades.append(tr)
    res.status = "traded"
    return res


def _close(tr: Trade, when, px, reason, cfg: GapDownConfig):
    tr.exit_time, tr.exit, tr.reason = when, float(px), reason
    net = (tr.entry - tr.exit) - cfg.cost_pct_per_side * (tr.entry + tr.exit)
    tr.points = net
    tr.pct = net / tr.entry * 100
    tr.r_multiple = net / tr.risk if np.isfinite(tr.risk) and tr.risk > 0 else np.nan


def backtest(df: pd.DataFrame, cfg: GapDownConfig | None = None):
    cfg = cfg or GapDownConfig()
    days, trades = [], []
    prev = np.nan
    for d, day in df.groupby(df.index.date):
        r = run_day(day, cfg, prev)
        days.append({"date": d, "status": r.status, "gap_pct": r.gap_pct})
        trades += [asdict(t) for t in r.trades]
        prev = float(day.sort_index()["close"].iloc[-1])
    return pd.DataFrame(days), pd.DataFrame(trades)


def summarize(trades: pd.DataFrame, days: pd.DataFrame | None = None) -> dict:
    out: dict = {"trades": len(trades)}
    if days is not None:
        out["sessions"] = len(days)
        out["gap_down_days"] = int((~days["status"].isin(["no_gap", "skipped:no_prev_close"])).sum())
    if trades.empty:
        return out
    p = trades["pct"]
    out.update(
        win_rate=round((p > 0).mean(), 3),
        total_pct=round(p.sum(), 2),
        avg_pct=round(p.mean(), 3),
        best_pct=round(p.max(), 2),
        worst_pct=round(p.min(), 2),
        exits=trades["reason"].value_counts().to_dict(),
    )
    r = trades["r_multiple"].dropna()
    if len(r):
        out.update(total_r=round(r.sum(), 2), avg_r=round(r.mean(), 3))
    return out
