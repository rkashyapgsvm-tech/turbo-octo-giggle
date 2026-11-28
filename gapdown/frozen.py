"""The Gap-Down Hold rules as frozen on 27 Nov 2026, re-frozen on 28 Nov 2026
with the gap-down entry at the 09:18 close, skipping days whose gap has
filled by then (before any forward session was scored).

Every value is spelled out, so later changes to GapDownConfig's defaults
can't change the forward test. Don't edit this file.
"""

from datetime import date, time

from .strategy import GapDownConfig

FROZEN_ON = date(2026, 11, 27)  # forward test scores sessions AFTER this date

FROZEN = GapDownConfig(
    session_open=time(9, 15), bar_minutes=5, exit_time=time(15, 15),
    min_gap_pct=0.0, max_gap_pct=None,
    confirm_minutes=0, require_red_confirm=False,
    entry="at_time", entry_at=time(9, 18), entry_at_price="close", entry_at_skip_filled=True, entry_deadline=time(11, 0), retrace_frac=0.5,
    stop="swing_high", stop_buffer_pct=0.0005, stop_pct=0.005, swing_bars=2, swing_lookback_days=5,
    gapup_short=True, gapup_max_pct=0.005, gapup_entry="retest", gapup_stop="bounce_high", swing_low_bars=2,
    cost_pct_per_side=0.0003,
)
