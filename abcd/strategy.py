"""Intraday ABCD continuation: trade the CD leg of an impulse -> pullback -> resume move.

Bullish: A (swing low) -> B (swing high, the impulse) -> C (higher low, a 38.2-78.6 %
pullback of AB) -> D = C + AB. Bearish is the mirror image.

Swings are found with a zigzag that confirms a pivot only after price has
reversed a set distance from it, so nothing here looks ahead: a pivot is known
on the bar that confirms it, not on the bar where it printed.

Input data: a DataFrame of intraday candles with a DatetimeIndex (exchange
local time, candle START time) and columns open, high, low, close, volume.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from .config import ABCDConfig

LONG, SHORT = 1, -1


@dataclass
class Pivot:
    idx: int  # bar where the extreme printed
    price: float
    kind: int  # +1 swing high, -1 swing low
    confirmed: int  # bar on which it became known


@dataclass
class Trade:
    date: object
    side: int
    entry_time: datetime
    entry: float
    stop: float
    target: float
    a: float = np.nan
    b: float = np.nan
    c: float = np.nan
    retrace: float = np.nan
    exit_time: datetime | None = None
    exit: float | None = None
    reason: str = ""
    risk: float = 0.0
    r_multiple: float = 0.0  # net of costs


@dataclass
class DayResult:
    date: object
    status: str  # traded / no_signal / skipped:<why>
    trades: list[Trade] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    pivots: list[Pivot] = field(default_factory=list)


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def bar_atr(day: pd.DataFrame, n: int) -> np.ndarray:
    prev_c = day["close"].shift(1)
    tr = pd.concat([day["high"] - day["low"], (day["high"] - prev_c).abs(), (day["low"] - prev_c).abs()],
                   axis=1).max(axis=1)
    return tr.rolling(n, min_periods=1).mean().to_numpy(dtype=float)


def session_vwap(day: pd.DataFrame) -> np.ndarray | None:
    vol = day["volume"].fillna(0)
    if vol.sum() <= 0:
        return None  # indices have no volume -> VWAP filter is skipped
    tp = (day["high"] + day["low"] + day["close"]) / 3
    return ((tp * vol).cumsum() / vol.cumsum().replace(0, np.nan)).to_numpy(dtype=float)


class ZigZag:
    """Online swing detector. Call update(i) once per closed bar, in order.
    Returns the pivot confirmed on that bar, if any."""

    def __init__(self, h, l, c, thr):
        self.h, self.l, self.c, self.thr = h, l, c, thr
        self.pivots: list[Pivot] = []
        self.dir = 0  # +1 tracking a running high, -1 tracking a running low, 0 undecided
        self.hi_i = self.lo_i = 0

    def update(self, i: int) -> Pivot | None:
        h, l, c, thr = self.h, self.l, self.c, self.thr[i]
        if self.dir == 0:
            if h[i] > h[self.hi_i]:
                self.hi_i = i
            if l[i] < l[self.lo_i]:
                self.lo_i = i
            if c[i] <= h[self.hi_i] - thr and self.hi_i < i:
                if self.lo_i < self.hi_i:  # the low before the high is the first swing low
                    self._add(self.lo_i, l[self.lo_i], -1, i)
                p = self._add(self.hi_i, h[self.hi_i], +1, i)
                self.dir, self.lo_i = -1, self._argext(l, self.hi_i + 1, i, min)
                return p
            if c[i] >= l[self.lo_i] + thr and self.lo_i < i:
                if self.hi_i < self.lo_i:
                    self._add(self.hi_i, h[self.hi_i], +1, i)
                p = self._add(self.lo_i, l[self.lo_i], -1, i)
                self.dir, self.hi_i = +1, self._argext(h, self.lo_i + 1, i, max)
                return p
            return None
        if self.dir == +1:
            if h[i] > h[self.hi_i]:
                self.hi_i = i
            elif c[i] <= h[self.hi_i] - thr:
                p = self._add(self.hi_i, h[self.hi_i], +1, i)
                self.dir, self.lo_i = -1, self._argext(l, self.hi_i + 1, i, min)
                return p
            return None
        if l[i] < l[self.lo_i]:
            self.lo_i = i
        elif c[i] >= l[self.lo_i] + thr:
            p = self._add(self.lo_i, l[self.lo_i], -1, i)
            self.dir, self.hi_i = +1, self._argext(h, self.lo_i + 1, i, max)
            return p
        return None

    def _add(self, idx, price, kind, conf) -> Pivot:
        p = Pivot(idx, float(price), kind, conf)
        self.pivots.append(p)
        return p

    @staticmethod
    def _argext(arr, start, end, fn):
        rng = range(start, end + 1)
        return fn(rng, key=lambda k: arr[k]) if start <= end else end


# ----------------------------------------------------------------------------
# one session
# ----------------------------------------------------------------------------

def run_day(day: pd.DataFrame, cfg: ABCDConfig) -> DayResult:
    day = day.sort_index()
    d = day.index[0].date()
    res = DayResult(date=d, status="no_signal")
    if len(day) < 6:
        res.status = "skipped:incomplete_session"
        return res

    bar = timedelta(minutes=cfg.bar_minutes)
    first_entry = datetime.combine(d, cfg.first_entry_time)
    last_entry = datetime.combine(d, cfg.last_entry_time)
    exit_at = datetime.combine(d, cfg.exit_time)

    t = day.index.to_list()
    o, h, l, c, v = (day[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume"))
    atr = bar_atr(day, cfg.atr_bars)
    thr = np.maximum(cfg.pivot_atr_mult * atr, cfg.pivot_min_pct * c)
    vw = session_vwap(day) if cfg.use_vwap else None
    has_volume = np.nansum(v) > 0
    zz = ZigZag(h, l, c, thr)

    def log(kind, i, side, **kw):
        res.events.append({"date": d, "time": t[i], "event": kind, "side": side, **kw})

    trade: Trade | None = None
    stop = np.nan
    pending: dict | None = None  # b_break setups waiting for a close beyond B
    n = len(t)

    for i in range(n):
        # ---- manage an open trade on this bar (entry happened at its open or earlier)
        if trade is not None:
            if _manage_bar(trade, i, t, o, h, l, c, stop, cfg, exit_at, bar):
                res.trades.append(trade)
                trade = None
            elif cfg.breakeven_r is not None:
                fav = (h[i] - trade.entry) if trade.side == LONG else (trade.entry - l[i])
                if fav >= cfg.breakeven_r * trade.risk:
                    stop = max(stop, trade.entry) if trade.side == LONG else min(stop, trade.entry)

        piv = zz.update(i)
        can_signal = (trade is None and len(res.trades) < cfg.max_trades_per_day
                      and t[i] + bar >= first_entry and t[i] + bar <= last_entry and i + 1 < n)

        # ---- a b_break setup waiting on its trigger
        if pending is not None and trade is None:
            s = pending
            if (c[i] - s["c"]) * s["side"] <= 0:
                log("invalidated", i, s["side"], why="broke_c")
                pending = None
            elif (c[i] - s["b"]) * s["side"] > 0 and can_signal:
                trade, stop = _open(s, i + 1, t, o, atr[i], cfg, d, log)
                pending = None
                if trade is not None:
                    continue  # managed from the next bar on
            elif not can_signal and t[i] + bar > last_entry:
                pending = None

        # ---- a newly confirmed swing may complete A-B-C
        if piv is None or len(zz.pivots) < 3 or trade is not None:
            continue
        a, b, cc = zz.pivots[-3:]
        side = LONG if cc.kind == -1 else SHORT
        setup, why = _check_pattern(a, b, cc, side, i, c, v, vw, atr, has_volume, cfg)
        if setup is None:
            if why:
                log("filtered", i, side, why=why)
            continue
        log("setup", i, side, a=a.price, b=b.price, c=cc.price, retrace=round(setup["retrace"], 3))
        if not can_signal:
            continue
        if cfg.entry_mode == "b_break":
            pending = setup
        else:
            trade, stop = _open(setup, i + 1, t, o, atr[i], cfg, d, log)

    if trade is not None:
        _close(trade, t[n - 1], c[n - 1], "end_of_data", cfg)
        res.trades.append(trade)
    res.pivots = zz.pivots
    if res.trades:
        res.status = "traded"
    return res


def _check_pattern(a: Pivot, b: Pivot, cc: Pivot, side, i, c, v, vw, atr, has_volume, cfg: ABCDConfig):
    ab = (b.price - a.price) * side
    bc = (b.price - cc.price) * side
    if ab <= 0 or bc <= 0:
        return None, None
    if ab < cfg.min_ab_atr * atr[i]:
        return None, "small_impulse"
    retrace = bc / ab
    if retrace < cfg.min_retrace:
        return None, "shallow_pullback"
    if retrace > cfg.max_retrace:
        return None, "deep_pullback"  # also covers C beyond A
    ab_bars = max(b.idx - a.idx, 1)
    if cc.idx - b.idx > cfg.max_bc_time_ratio * ab_bars:
        return None, "slow_pullback"
    if (c[i] - b.price) * side >= 0:
        return None, "already_past_b"
    if cfg.use_vwap and vw is not None and np.isfinite(vw[i]) and (c[i] - vw[i]) * side <= 0:
        return None, "against_vwap"
    if cfg.use_volume and has_volume:
        ab_vol = np.mean(v[a.idx + 1: b.idx + 1])
        bc_vol = np.mean(v[b.idx + 1: cc.idx + 1])
        if ab_vol > 0 and bc_vol > cfg.max_bc_volume_ratio * ab_vol:
            return None, "heavy_pullback"
    target = float(cc.price + side * cfg.cd_ab_ratio * ab)
    return {"side": side, "a": a.price, "b": b.price, "c": cc.price, "target": target, "retrace": retrace}, None


def _open(s, j, t, o, atr_i, cfg: ABCDConfig, d, log):
    side = s["side"]
    entry = float(o[j])
    stop = float(s["c"] - side * cfg.stop_buffer_atr * atr_i)
    risk = (entry - stop) * side
    reward = (s["target"] - entry) * side
    if risk <= 0 or reward <= 0:
        log("filtered", j, side, why="gapped_past_level")
        return None, np.nan
    if reward / risk < cfg.min_rr:
        log("filtered", j, side, why="low_reward_risk")
        return None, np.nan
    tr = Trade(date=d, side=side, entry_time=t[j], entry=entry, stop=stop, target=s["target"],
               a=s["a"], b=s["b"], c=s["c"], retrace=float(s["retrace"]), risk=float(risk))
    log("entry", j, side, price=entry)
    return tr, stop


def _manage_bar(tr: Trade, k, t, o, h, l, c, stop, cfg: ABCDConfig, exit_at, bar) -> bool:
    side = tr.side
    hit_stop = l[k] <= stop if side == LONG else h[k] >= stop
    hit_tgt = h[k] >= tr.target if side == LONG else l[k] <= tr.target
    if hit_stop:  # conservative: stop first if both touched
        px = min(o[k], stop) if side == LONG else max(o[k], stop)
        _close(tr, t[k], px, "stop" if stop != tr.entry else "breakeven", cfg)
        return True
    if hit_tgt:
        px = max(o[k], tr.target) if side == LONG else min(o[k], tr.target)
        _close(tr, t[k], px, "target", cfg)
        return True
    if t[k] + bar >= exit_at:
        _close(tr, t[k], c[k], "time", cfg)
        return True
    return False


def _close(tr: Trade, when, px, reason, cfg: ABCDConfig):
    tr.exit_time, tr.exit, tr.reason = when, float(px), reason
    gross = (tr.exit - tr.entry) * tr.side
    costs = cfg.cost_pct_per_side * (tr.entry + tr.exit)
    tr.r_multiple = float((gross - costs) / tr.risk)
