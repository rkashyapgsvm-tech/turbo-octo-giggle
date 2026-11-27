"""Parameters for the Confirmed ORB strategy. See STRATEGY.md for the reasoning."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import time


@dataclass(frozen=True)
class ORBConfig:
    # --- session / range -------------------------------------------------
    session_open: time = time(9, 15)
    or_minutes: int = 15
    bar_minutes: int = 5
    last_entry_time: time = time(11, 30)  # breakout candle must CLOSE by this time
    exit_time: time = time(15, 15)  # flat by this time

    # --- day filter (multiples of daily ATR) ------------------------------
    atr_period: int = 14
    min_or_atr: float = 0.15
    max_or_atr: float = 0.80
    max_gap_atr: float = 1.0

    # --- breakout-candle filters -----------------------------------------
    buffer_or_frac: float = 0.10  # buffer = max(frac * OR width, pct * price)
    buffer_pct: float = 0.0005
    min_body_frac: float = 0.50  # body / candle range
    close_location: float = 0.30  # close within top/bottom 30% of candle
    min_volume_mult: float = 1.5  # vs avg post-OR volume so far today
    use_vwap: bool = True
    max_extension_or: float = 0.50  # close at most this * OR width beyond level

    # --- fakeout handling -------------------------------------------------
    hold_bars: int = 1  # candles that must hold outside the range before entry
    lock_side_on_fakeout: bool = True
    stop_day_on_double_fakeout: bool = True

    # --- trade management -------------------------------------------------
    target_r: float = 2.0
    breakeven_r: float | None = 1.0
    exit_on_close_inside: bool = True
    max_trades_per_day: int = 1

    # --- gap-down days: hold till the time exit ----------------------------
    # On a day that opens at least `gap_down_min_pct` below the prior close,
    # a short is not taken off at the fixed target or on a close back inside
    # the range: it rides until `exit_time` (15:15). The stop (and the move to
    # break-even) still applies.
    gap_down_hold: bool = True
    gap_down_min_pct: float = 0.0025  # 0.25 % below prior close
    gap_down_hold_longs: bool = False  # also hold longs on gap-down days
    gap_down_skip_failure_exit: bool = True  # False: still exit on a close back inside the OR

    # --- costs / sizing ---------------------------------------------------
    cost_pct_per_side: float = 0.0003  # brokerage + taxes + slippage, per side
    risk_per_trade: float = 0.01

    # --- switches used to build the naive baseline -------------------------
    use_day_filter: bool = True
    use_candle_filters: bool = True


def naive_config(base: ORBConfig | None = None) -> ORBConfig:
    """Plain ORB: first candle close beyond the range, no filters, no hold.

    Uses the same stop/target/exit rules so the comparison isolates the
    fakeout filters.
    """
    base = base or ORBConfig()
    return replace(
        base,
        use_day_filter=False,
        use_candle_filters=False,
        use_vwap=False,
        buffer_or_frac=0.0,
        buffer_pct=0.0,
        hold_bars=0,
        lock_side_on_fakeout=False,
        stop_day_on_double_fakeout=False,
        last_entry_time=base.exit_time,
    )
