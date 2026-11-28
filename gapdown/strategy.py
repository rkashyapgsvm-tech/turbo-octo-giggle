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
    # entry="open": short at the open of the first bar after the window.
    # entry="break_low": after the window, short when price trades below the
    #   window's low (sell-stop; fill at that level, or the bar open if it
    #   gaps below), up to `entry_deadline`. Needs confirm_minutes > 0.
    # entry="retrace": sell limit at day_open + retrace_frac x gap (a bounce
    #   back toward the prior close), filled when a bar's high reaches it, up
    #   to `entry_deadline`; no fill = no trade. Works with confirm_minutes=0.
    # entry="at_time": short at the 1-min candle at `entry_at` (needs 1-min
    #   data), at its close (default) or open. With entry_at_skip_filled,
    #   skip the day if price is back at/above the prior close by then.
    entry: str = "at_time"
    entry_at: time = time(9, 18)
    entry_at_price: str = "close"
    entry_at_skip_filled: bool = False
    entry_deadline: time = time(11, 0)
    retrace_frac: float = 0.5

    # Stop: "swing_high" = most recent swing high before entry that is above
    #       the entry price (default; see swing_bars / swing_lookback_days),
    #       "prev_close" = the gap fills, "pct" = stop_pct above
    #       entry, "range_high" = high of the confirm window (needs
    #       confirm_minutes > 0, since it is unknown at the open), "none".
    stop: str = "swing_high"
    stop_buffer_pct: float = 0.0005
    stop_pct: float = 0.005
    swing_bars: int = 2  # pivot high: high above this many bars on each side
    swing_lookback_days: int = 5  # sessions searched for a swing high

    # --- small gap-up days (separate setup, also a short) -----------------
    # Open above the prior close by at most `gapup_max_pct`: short when price
    # breaks the most recent intact swing low (below the prior close), stop at
    # the prior close + stop_buffer_pct, entries until `entry_deadline`, hold
    # till exit_time.
    gapup_short: bool = True
    gapup_max_pct: float = 0.005
    # "retest": after the swing low breaks, wait for a bounce back up to it
    #   and a candle that touches it and closes back below; short the next
    #   candle's open (by entry_deadline).
    # "retest_limit": sell limit at the level as soon as price trades back up.
    # "break": sell the break itself.
    gapup_entry: str = "retest"
    # "bounce_high": highest high of the bounce after the break (needs
    #   gapup_entry="retest"); "prev_close": the previous day's close.
    gapup_stop: str = "bounce_high"
    swing_low_bars: int = 2

    cost_pct_per_side: float = 0.0003


@dataclass
class Trade:
    date: object
    entry_time: datetime
    entry: float
    stop: float
    gap_pct: float
    setup: str = "gap_down"  # gap_down / gap_up
    swing_time: datetime | None = None  # when the swing high used as stop formed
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


def swing_highs(hist: pd.DataFrame, n: int) -> pd.Series:
    """Confirmed pivot highs in `hist`: a bar whose high is above the n bars
    before it and not below the n bars after it (all inside `hist`)."""
    h = hist["high"].to_numpy(dtype=float)
    keep = np.zeros(len(h), dtype=bool)
    for i in range(n, len(h) - n):
        if h[i] > h[i - n:i].max() and h[i] >= h[i + 1:i + n + 1].max():
            keep[i] = True
    return hist["high"][keep]


def prior_swing_high(hist: pd.DataFrame | None, above: float, n: int) -> tuple[float, object] | None:
    """Most recent swing high in `hist` that is above `above`."""
    if hist is None or len(hist) < 2 * n + 1:
        return None
    sh = swing_highs(hist, n)
    sh = sh[sh > above]
    if sh.empty:
        return None
    return float(sh.iloc[-1]), sh.index[-1]


def _stopped_on_entry_bar(fine, ts, bar, fills, stop) -> bool:
    """The entry bar touched both the entry level and the stop. With finer
    bars (e.g. 1-min) for that bar, check whether the stop came after the
    fill. Without them, assume it did (conservative). In the fill minute
    itself, count it stopped only if that minute closed at or above the stop."""
    if fine is None:
        return True
    sub = fine[(fine.index >= ts) & (fine.index < ts + bar)]
    filled = False
    for _, m in sub.iterrows():
        if not filled:
            if fills(m):
                filled = True
                if m["close"] >= stop:
                    return True
            continue
        if m["high"] >= stop:
            return True
    return not filled  # fine data didn't show the fill -> stay conservative


def run_day(day: pd.DataFrame, cfg: GapDownConfig, prev_close: float,
            history: pd.DataFrame | None = None, fine: pd.DataFrame | None = None) -> DayResult:
    """`history`: candles before this session (needed for stop="swing_high")."""
    day = day.sort_index()
    d = day.index[0].date()
    if not np.isfinite(prev_close) or prev_close <= 0:
        return DayResult(d, "skipped:no_prev_close")
    day_open = float(day["open"].iloc[0])
    gap = day_open / prev_close - 1
    res = DayResult(d, "no_gap", gap_pct=gap)
    if gap >= 0:
        if cfg.gapup_short and gap <= cfg.gapup_max_pct:
            return _gap_up_day(day, cfg, prev_close, history, res, fine)
        return res
    if gap > -cfg.min_gap_pct:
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

    if cfg.entry not in ("open", "break_low", "retrace", "at_time"):
        raise ValueError(f"unknown entry {cfg.entry!r}")
    if cfg.entry == "break_low" and cfg.confirm_minutes <= 0:
        raise ValueError("entry='break_low' needs confirm_minutes > 0")

    if cfg.confirm_minutes > 0:
        last = float(window["close"].iloc[-1])
        if last >= prev_close:
            res.status = "skipped:gap_filled"
            return res
        if cfg.require_red_confirm and last >= day_open:
            res.status = "skipped:no_follow_through"
            return res

    if cfg.entry == "retrace":
        level = day_open + cfg.retrace_frac * (prev_close - day_open)
        deadline = datetime.combine(d, cfg.entry_deadline)
        trig = None
        for k, (ts, row) in enumerate(after.iterrows()):
            if ts >= deadline or ts + bar > exit_at:
                break
            if row["high"] >= level:
                trig = k
                break
        if trig is None:
            res.status = "skipped:no_retrace"
            return res
        entry = max(float(after["open"].iloc[trig]), level)
        seen = pd.concat([window, after.iloc[:trig]])
        after = after.iloc[trig:]
    elif cfg.entry == "break_low":
        level = float(window["low"].min())
        deadline = datetime.combine(d, cfg.entry_deadline)
        trig = None
        for k, (ts, row) in enumerate(after.iterrows()):
            if ts >= deadline or ts + bar > exit_at:
                break
            if row["low"] < level:
                trig = k
                break
            if row["high"] >= prev_close:  # gap filled before the break
                res.status = "skipped:gap_filled"
                return res
        if trig is None:
            res.status = "skipped:no_break"
            return res
        entry = min(float(after["open"].iloc[trig]), level)
        seen = pd.concat([window, after.iloc[:trig]])
        after = after.iloc[trig:]
    elif cfg.entry == "at_time":
        if fine is None or fine.empty:
            res.status = "skipped:no_1min_data"
            return res
        ts_e = datetime.combine(d, cfg.entry_at)
        fm = fine[(fine.index >= ts_e) & (fine.index < ts_e + bar)].sort_index()
        if fm.empty:
            res.status = "skipped:no_1min_data"
            return res
        if cfg.entry_at_price not in ("open", "close"):
            raise ValueError(f"unknown entry_at_price {cfg.entry_at_price!r}")
        entry_ts, entry = fm.index[0], float(fm[cfg.entry_at_price].iloc[0])
        # first minute whose price action comes after the fill
        watch_from = entry_ts + timedelta(minutes=1) if cfg.entry_at_price == "close" else entry_ts
        if cfg.entry_at_skip_filled and entry >= prev_close:
            res.status = "skipped:gap_filled"
            return res
        closed = (after.index + bar) <= watch_from
        seen = pd.concat([window, after[closed]])
        after = after[~closed]
    else:
        entry = float(after["open"].iloc[0])
        seen = window
    swing_at = None
    if cfg.stop == "swing_high":
        hist = seen if history is None else pd.concat([history, seen])
        found = prior_swing_high(hist, entry, cfg.swing_bars)
        if found is None:
            res.status = "skipped:no_swing_high"
            return res
        stop = found[0] * (1 + cfg.stop_buffer_pct)
        swing_at = found[1]
    elif cfg.stop == "range_high":
        if cfg.confirm_minutes <= 0:
            raise ValueError("stop='range_high' needs confirm_minutes > 0 (it is unknown at the open)")
        stop = float(seen["high"].max()) * (1 + cfg.stop_buffer_pct)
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

    tr = Trade(date=d, entry_time=entry_ts if cfg.entry == "at_time" else after.index[0], entry=entry,
               stop=stop, gap_pct=gap, swing_time=swing_at,
               risk=stop - entry if np.isfinite(stop) else np.nan)
    if cfg.entry == "retrace":
        fills = lambda m: m["high"] >= entry  # noqa: E731
    else:
        fills = lambda m: m["low"] <= entry  # noqa: E731
    for k, (ts, row) in enumerate(after.iterrows()):
        if k == 0 and cfg.entry == "at_time":
            # entry bar: only the 1-min candles from the entry minute on count
            sub = fine[(fine.index >= watch_from) & (fine.index < ts + bar)]
            hit = sub[sub["high"] >= stop]
            if not hit.empty:
                hts = hit.index[0]
                px = stop if (hts == entry_ts and cfg.entry_at_price == "open") else max(float(hit["open"].iloc[0]), stop)
                _close(tr, hts, px, "stop", cfg)
                break
            if ts + bar >= exit_at:
                _close(tr, ts, row["close"], "time", cfg)
                break
            continue
        if row["high"] >= stop:
            if k == 0 and cfg.entry != "open" and not _stopped_on_entry_bar(fine, ts, bar, fills, stop):
                if ts + bar >= exit_at:
                    _close(tr, ts, row["close"], "time", cfg)
                    break
                continue
            # entry bar of a sell-stop entry: assume the worst (high came after
            # the fill), but its open was before the fill, so exit at the stop
            gap_px = stop if (k == 0 and cfg.entry != "open") else max(row["open"], stop)
            _close(tr, ts, gap_px, "stop", cfg)
            break
        if ts + bar >= exit_at:
            _close(tr, ts, row["close"], "time", cfg)
            break
    else:
        _close(tr, after.index[-1], after["close"].iloc[-1], "end_of_data", cfg)
    res.trades.append(tr)
    res.status = "traded"
    return res


def _gap_up_day(day, cfg: GapDownConfig, prev_close, history, res: DayResult, fine=None) -> DayResult:
    """Small gap up: short the break of the latest intact swing low below the
    prior close; stop at the prior close; hold till exit_time."""
    d = day.index[0].date()
    bar = timedelta(minutes=cfg.bar_minutes)
    exit_at = datetime.combine(d, cfg.exit_time)
    deadline = datetime.combine(d, cfg.entry_deadline)
    stop = prev_close * (1 + cfg.stop_buffer_pct)
    if cfg.gapup_stop == "bounce_high" and cfg.gapup_entry != "retest":
        raise ValueError("gapup_stop='bounce_high' needs gapup_entry='retest'")
    if cfg.gapup_stop not in ("bounce_high", "prev_close"):
        raise ValueError(f"unknown gapup_stop {cfg.gapup_stop!r}")
    n = cfg.swing_low_bars
    hist = day if history is None else pd.concat([history, day])
    t0 = len(hist) - len(day)  # index of today's first bar in hist
    lows = hist["low"].to_numpy(dtype=float)
    opens = hist["open"].to_numpy(dtype=float)
    highs = hist["high"].to_numpy(dtype=float)
    idx = hist.index

    for k in range(t0, len(hist)):
        ts = idx[k]
        if ts >= deadline or ts + bar > exit_at:
            break
        level = _intact_swing_low(lows, k, n, below=prev_close)
        if level is None or lows[k] >= level[0]:
            continue
        lvl, piv = level
        if cfg.gapup_entry == "break":
            entry = min(opens[k], lvl)
            fills = lambda m, e=entry: m["low"] <= e  # noqa: E731
        elif cfg.gapup_entry == "retest":
            closes = hist["close"].to_numpy(dtype=float)
            k2, bounce_hi = None, -np.inf
            for j in range(k + 1, len(hist) - 1):
                if idx[j] >= deadline or idx[j + 1] + bar > exit_at:
                    break
                bounce_hi = max(bounce_hi, highs[j])
                if highs[j] >= lvl and closes[j] < lvl:  # touched and rejected
                    k2 = j + 1
                    break
            if k2 is None or idx[k2] >= deadline:
                res.status = "skipped:no_retest"
                return res
            k = k2
            ts = idx[k]
            entry = opens[k]
            if cfg.gapup_stop == "bounce_high":
                stop = bounce_hi * (1 + cfg.stop_buffer_pct)
            fills = lambda m: True  # noqa: E731  (market entry at the open)
        elif cfg.gapup_entry == "retest_limit":
            k2 = next((j for j in range(k + 1, len(hist))
                       if idx[j] < deadline and idx[j] + bar <= exit_at and highs[j] >= lvl), None)
            if k2 is None:
                res.status = "skipped:no_retest"
                return res
            k = k2
            ts = idx[k]
            entry = max(opens[k], lvl)
            fills = lambda m, e=entry: m["high"] >= e  # noqa: E731
        else:
            raise ValueError(f"unknown gapup_entry {cfg.gapup_entry!r}")
        if entry >= stop:
            if cfg.gapup_entry in ("retest", "retest_limit"):
                res.status = "skipped:retest_above_stop"
                return res
            continue
        level = (lvl, piv)
        tr = Trade(date=d, entry_time=ts, entry=entry, stop=stop, gap_pct=res.gap_pct, setup="gap_up",
                   swing_time=idx[level[1]], risk=stop - entry)
        for j in range(k, len(hist)):
            tj = idx[j]
            if highs[j] >= stop:
                if j == k and not _stopped_on_entry_bar(fine, tj, bar, fills, stop):
                    continue
                _close(tr, tj, stop if j == k else max(opens[j], stop), "stop", cfg)
                break
            if tj + bar >= exit_at:
                _close(tr, tj, hist["close"].iloc[j], "time", cfg)
                break
        else:
            _close(tr, idx[-1], hist["close"].iloc[-1], "end_of_data", cfg)
        res.trades.append(tr)
        res.status = "traded"
        return res
    res.status = "skipped:no_swing_low_break"
    return res


def _intact_swing_low(lows: np.ndarray, k: int, n: int, below: float):
    """Most recent pivot low confirmed before bar k (n bars each side, all
    before k) that is below `below` and not yet broken by bars before k."""
    run_min = np.inf  # min low of bars after the candidate pivot, up to k-1
    for i in range(k - 1, n - 1, -1):
        if i + n <= k - 1:  # pivot needs n confirming bars before bar k
            li = lows[i]
            if li < lows[i - n:i].min() and li <= lows[i + 1:i + n + 1].min():
                if li < below and run_min >= li:
                    return li, i
        run_min = min(run_min, lows[i])
    return None


def _close(tr: Trade, when, px, reason, cfg: GapDownConfig):
    tr.exit_time, tr.exit, tr.reason = when, float(px), reason
    net = (tr.entry - tr.exit) - cfg.cost_pct_per_side * (tr.entry + tr.exit)
    tr.points = net
    tr.pct = net / tr.entry * 100
    tr.r_multiple = net / tr.risk if np.isfinite(tr.risk) and tr.risk > 0 else np.nan


def backtest(df: pd.DataFrame, cfg: GapDownConfig | None = None, fine: pd.DataFrame | None = None):
    """`fine`: optional finer candles (e.g. 1-min) over the same period, used
    only to tell whether the stop came before or after the fill when both
    happen inside one entry bar."""
    cfg = cfg or GapDownConfig()
    fine_by_day = {d: g for d, g in fine.groupby(fine.index.date)} if fine is not None else {}
    days, trades = [], []
    prev = np.nan
    sessions = list(df.groupby(df.index.date))
    for k, (d, day) in enumerate(sessions):
        hist = None
        if (cfg.stop == "swing_high" or cfg.gapup_short) and k > 0:
            hist = pd.concat([s for _, s in sessions[max(0, k - cfg.swing_lookback_days):k]])
        r = run_day(day, cfg, prev, hist, fine_by_day.get(d))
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
