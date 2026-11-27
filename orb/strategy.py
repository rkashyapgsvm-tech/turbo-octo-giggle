"""Confirmed Opening Range Breakout: trades a breakout only after it proves
itself, and treats a breakout that falls back into the range as a fakeout.

Input data: a DataFrame of intraday candles with a DatetimeIndex (exchange
local time, candle START time) and columns open, high, low, close, volume.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from .config import ORBConfig

LONG, SHORT = 1, -1


@dataclass
class Trade:
    date: object
    side: int
    entry_time: datetime
    entry: float
    stop: float
    target: float
    exit_time: datetime | None = None
    exit: float | None = None
    reason: str = ""
    risk: float = 0.0
    hold_to_close: bool = False  # gap-down day: ignore target / failure exit
    r_multiple: float = 0.0  # net of costs


@dataclass
class DayResult:
    date: object
    status: str  # traded / skipped:<why> / no_signal / fakeouts
    or_high: float = np.nan
    or_low: float = np.nan
    trades: list[Trade] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------

def daily_context(df: pd.DataFrame, cfg: ORBConfig) -> pd.DataFrame:
    """Per-day ATR (known before the day opens) and previous close."""
    daily = df.groupby(df.index.date).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")
    )
    prev_close = daily["close"].shift(1)
    tr = pd.concat(
        [daily["high"] - daily["low"], (daily["high"] - prev_close).abs(), (daily["low"] - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(cfg.atr_period, min_periods=min(5, cfg.atr_period)).mean().shift(1)
    return pd.DataFrame({"atr": atr, "prev_close": prev_close})


def _vwap(day: pd.DataFrame) -> pd.Series | None:
    vol = day["volume"].fillna(0)
    if vol.sum() <= 0:
        return None  # indices have no volume -> VWAP filter is skipped
    tp = (day["high"] + day["low"] + day["close"]) / 3
    return (tp * vol).cumsum() / vol.cumsum().replace(0, np.nan)


def _combine(d, t) -> datetime:
    return datetime.combine(d, t)


# ----------------------------------------------------------------------------
# one session
# ----------------------------------------------------------------------------

def run_day(day: pd.DataFrame, cfg: ORBConfig, atr: float = np.nan, prev_close: float = np.nan) -> DayResult:
    day = day.sort_index()
    d = day.index[0].date()
    bar = timedelta(minutes=cfg.bar_minutes)
    or_end = _combine(d, cfg.session_open) + timedelta(minutes=cfg.or_minutes)
    last_entry = _combine(d, cfg.last_entry_time)
    exit_at = _combine(d, cfg.exit_time)

    or_bars = day[day.index < or_end]
    post = day[day.index >= or_end]
    res = DayResult(date=d, status="no_signal")
    if len(or_bars) == 0 or len(post) < 2:
        res.status = "skipped:incomplete_session"
        return res

    or_high, or_low = float(or_bars["high"].max()), float(or_bars["low"].min())
    width = or_high - or_low
    mid = (or_high + or_low) / 2
    res.or_high, res.or_low = or_high, or_low
    if width <= 0:
        res.status = "skipped:zero_range"
        return res

    # ---- day filter -------------------------------------------------------
    if cfg.use_day_filter and np.isfinite(atr) and atr > 0:
        if width < cfg.min_or_atr * atr:
            res.status = "skipped:or_too_narrow"
            return res
        if width > cfg.max_or_atr * atr:
            res.status = "skipped:or_too_wide"
            return res
        if np.isfinite(prev_close) and abs(day["open"].iloc[0] - prev_close) > cfg.max_gap_atr * atr:
            res.status = "skipped:gap_too_large"
            return res

    gap_down = (
        cfg.gap_down_hold
        and np.isfinite(prev_close)
        and prev_close > 0
        and day["open"].iloc[0] <= prev_close * (1 - cfg.gap_down_min_pct)
    )
    if gap_down:
        res.events.append({"date": d, "time": day.index[0], "event": "gap_down", "side": SHORT,
                           "gap_pct": float(day["open"].iloc[0] / prev_close - 1)})

    vwap = _vwap(day) if cfg.use_vwap else None
    has_volume = day["volume"].fillna(0).sum() > 0
    or_vol = float(or_bars["volume"].fillna(0).mean())

    t = post.index.to_list()
    o, h, l, c, v = (post[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume"))
    vw = vwap.reindex(post.index).to_numpy() if vwap is not None else None

    locked: set[int] = set()
    fakeouts: set[int] = set()
    candidate: dict | None = None
    trades_today = 0
    i = 0
    n = len(post)

    def log(kind: str, idx: int, side: int, **kw):
        res.events.append({"date": d, "time": t[idx], "event": kind, "side": side, **kw})

    while i < n:
        if trades_today >= cfg.max_trades_per_day:
            break
        if cfg.stop_day_on_double_fakeout and len(fakeouts) == 2:
            break

        # ---- waiting on a candidate's hold confirmation --------------------
        if candidate is not None:
            side = candidate["side"]
            level = or_high if side == LONG else or_low
            back_inside = c[i] < level if side == LONG else c[i] > level
            if back_inside:
                log("fakeout", i, side, level=level)
                fakeouts.add(side)
                if cfg.lock_side_on_fakeout:
                    locked.add(side)
                candidate = None
                i += 1
                continue
            candidate["held"] += 1
            if candidate["held"] >= cfg.hold_bars:
                trade = _enter(candidate, i + 1, t, o, or_high, or_low, mid, cfg, exit_at, bar, d)
                candidate = None
                if trade is None:
                    i += 1
                    continue
                trade.hold_to_close = gap_down and (side == SHORT or cfg.gap_down_hold_longs)
                log("entry", i + 1, side, price=trade.entry, hold_to_close=trade.hold_to_close)
                i = _manage(trade, i + 1, t, o, h, l, c, or_high, or_low, cfg, exit_at, bar)
                res.trades.append(trade)
                trades_today += 1
                continue
            i += 1
            continue

        # ---- look for a fresh breakout candle --------------------------------
        if t[i] + bar > last_entry:
            break
        for side in (LONG, SHORT):
            if side in locked:
                continue
            ok, why = _is_breakout(i, side, o, h, l, c, v, vw, or_high, or_low, width, has_volume, or_vol, cfg)
            if ok:
                candidate = {"side": side, "idx": i, "held": 0, "lo": l[i], "hi": h[i]}
                log("candidate", i, side, close=c[i])
                break
            if why:
                log("filtered", i, side, why=why)
        if candidate is not None and cfg.hold_bars == 0:
            # no hold requirement: confirm right away on the same loop pass
            continue
        i += 1

    if res.trades:
        res.status = "traded"
    elif fakeouts:
        res.status = "fakeouts"
    return res


def _is_breakout(i, side, o, h, l, c, v, vw, or_high, or_low, width, has_volume, or_vol, cfg: ORBConfig):
    """Return (passes, reason_if_close_was_beyond_level_but_filtered)."""
    level = or_high if side == LONG else or_low
    buffer = max(cfg.buffer_or_frac * width, cfg.buffer_pct * level)
    beyond = c[i] - level if side == LONG else level - c[i]
    if beyond <= 0:
        return False, None  # never closed outside -> not even a breakout attempt
    if beyond <= buffer:
        return False, "close_within_buffer"
    if not cfg.use_candle_filters:
        return True, None

    rng = h[i] - l[i]
    body = abs(c[i] - o[i])
    if rng <= 0 or body / rng < cfg.min_body_frac:
        return False, "weak_body"
    if (c[i] - o[i]) * side <= 0:
        return False, "wrong_colour"
    loc = (c[i] - l[i]) / rng if side == LONG else (h[i] - c[i]) / rng
    if loc < 1 - cfg.close_location:
        return False, "rejection_wick"
    if beyond > cfg.max_extension_or * width:
        return False, "over_extended"
    if has_volume and cfg.min_volume_mult > 0:
        prior = v[:i]
        ref = prior.mean() if len(prior) else or_vol
        if np.isfinite(ref) and ref > 0 and v[i] < cfg.min_volume_mult * ref:
            return False, "low_volume"
    if cfg.use_vwap and vw is not None and np.isfinite(vw[i]):
        if (c[i] - vw[i]) * side <= 0:
            return False, "against_vwap"
    return True, None


def _enter(cand, j, t, o, or_high, or_low, mid, cfg, exit_at, bar, d) -> Trade | None:
    if j >= len(t) or t[j] + bar > exit_at:
        return None
    side = cand["side"]
    entry = o[j]
    # tighter of OR midpoint and breakout-candle extreme (never beyond opposite side)
    if side == LONG:
        stop = max(mid, cand["lo"])
    else:
        stop = min(mid, cand["hi"])
    risk = (entry - stop) * side
    if risk <= 0:
        return None  # gapped through the stop
    return Trade(date=d, side=side, entry_time=t[j], entry=entry, stop=stop,
                 target=entry + side * cfg.target_r * risk, risk=risk)


def _manage(tr: Trade, j, t, o, h, l, c, or_high, or_low, cfg: ORBConfig, exit_at, bar) -> int:
    """Walk bars from entry bar j until exit. Returns index of the next bar to scan."""
    side = tr.side
    stop = tr.stop
    n = len(t)
    k = j
    while k < n:
        hit_stop = l[k] <= stop if side == LONG else h[k] >= stop
        hit_tgt = not tr.hold_to_close and (h[k] >= tr.target if side == LONG else l[k] <= tr.target)
        if hit_stop:  # conservative: stop first if both touched
            px = min(o[k], stop) if side == LONG else max(o[k], stop)  # gap through stop
            _close(tr, t[k], px, "stop" if stop != tr.entry else "breakeven", cfg)
            return k + 1
        if hit_tgt:
            px = max(o[k], tr.target) if side == LONG else min(o[k], tr.target)
            _close(tr, t[k], px, "target", cfg)
            return k + 1
        if cfg.exit_on_close_inside and not (tr.hold_to_close and cfg.gap_down_skip_failure_exit):
            inside = c[k] < or_high if side == LONG else c[k] > or_low
            if inside:
                _close(tr, t[k], c[k], "failed_breakout", cfg)
                return k + 1
        if t[k] + bar >= exit_at:
            _close(tr, t[k], c[k], "time", cfg)
            return k + 1
        if cfg.breakeven_r is not None:
            fav = (h[k] - tr.entry) if side == LONG else (tr.entry - l[k])
            if fav >= cfg.breakeven_r * tr.risk:
                stop = max(stop, tr.entry) if side == LONG else min(stop, tr.entry)
        k += 1
    _close(tr, t[n - 1], c[n - 1], "end_of_data", cfg)
    return n


def _close(tr: Trade, when, px, reason, cfg: ORBConfig):
    tr.exit_time, tr.exit, tr.reason = when, float(px), reason
    gross = (tr.exit - tr.entry) * tr.side
    costs = cfg.cost_pct_per_side * (tr.entry + tr.exit)
    tr.r_multiple = (gross - costs) / tr.risk
