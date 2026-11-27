"""Parameters for the ABCD continuation strategy. See ABCD.md for the reasoning."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import time


@dataclass(frozen=True)
class ABCDConfig:
    # --- session ----------------------------------------------------------
    session_open: time = time(9, 15)
    bar_minutes: int = 5
    first_entry_time: time = time(9, 45)  # skip the noisy opening bars
    last_entry_time: time = time(13, 30)  # signal bar must CLOSE by this time (later setups rarely reach D)
    exit_time: time = time(15, 15)  # flat by this time

    # --- swing (pivot) detection --------------------------------------------
    atr_bars: int = 14  # rolling true range of intraday bars ("bar ATR")
    pivot_atr_mult: float = 1.5  # reversal, in bar ATRs, that confirms a swing
    pivot_min_pct: float = 0.0015  # ... and at least this fraction of price

    # --- pattern geometry ---------------------------------------------------
    min_ab_atr: float = 3.0  # impulse AB must be at least this many bar ATRs
    min_retrace: float = 0.382  # BC / AB
    max_retrace: float = 0.786
    max_bc_time_ratio: float = 2.0  # pullback may last at most 2x the impulse
    cd_ab_ratio: float = 1.0  # D = C + ratio * AB (AB = CD)

    # --- optional continuation filters (off by default: they cost more than they
    # saved in the 2026 Aug-Nov backtest; see ABCD.md) -----------------------
    use_vwap: bool = False  # long only above session VWAP, short only below
    use_volume: bool = False  # pullback volume must be lighter than impulse volume
    max_bc_volume_ratio: float = 1.0

    # --- entry / trade management -----------------------------------------
    entry_mode: str = "c_confirm"  # "c_confirm": open after C is confirmed; "b_break": close beyond B
    stop_buffer_atr: float = 0.25  # stop = C -/+ this many bar ATRs
    min_rr: float = 0.0  # skip if (D - entry) / (entry - stop) is below this (0 = off)
    breakeven_r: float | None = 1.0
    max_trades_per_day: int = 2

    # --- costs / sizing ---------------------------------------------------
    cost_pct_per_side: float = 0.0003
    risk_per_trade: float = 0.01


def filtered_config(base: ABCDConfig | None = None) -> ABCDConfig:
    """Same pattern and exits, with the VWAP, volume and 1.5x reward/risk filters on
    (the original defaults), for comparison."""
    base = base or ABCDConfig()
    return replace(base, use_vwap=True, use_volume=True, min_rr=1.5)
