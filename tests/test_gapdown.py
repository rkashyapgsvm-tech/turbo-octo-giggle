import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gapdown import GapDownConfig, backtest, run_day  # noqa: E402

CFG = GapDownConfig(entry="open")  # most tests exercise the 09:15-open entry
RETRACE = GapDownConfig()


def make_day(bars, date="2026-01-06", pad_to=75):
    bars = list(bars)
    last = bars[-1][3]
    while len(bars) < pad_to:
        bars.append((last, last + 0.05, last - 0.05, last, 100))
    idx = pd.date_range(f"{date} 09:15", periods=len(bars), freq="5min")
    return pd.DataFrame(bars, columns=["open", "high", "low", "close", "volume"], index=idx)


# prior close 102, opens 100 (~2 % gap down), first 15 min stays below 101
OPEN_RANGE = [(100.0, 100.8, 99.6, 99.8, 1000), (99.8, 100.2, 99.4, 99.5, 800), (99.5, 99.9, 99.2, 99.4, 700)]


CONFIRM = replace(CFG, confirm_minutes=15, stop="range_high")
GAPFILL = replace(CFG, stop="prev_close")


def prior_session(peak=103.0, date="2026-01-05"):
    """Yesterday: rises to a swing high at `peak` mid-day, closes at 102."""
    bars = [(101.0, 101.3, 100.9, 101.2, 500)] * 20
    bars += [(101.2, 101.8, 101.1, 101.7, 500), (101.7, 102.4, 101.6, 102.3, 500),
             (102.3, peak, 102.2, 102.6, 500),  # swing high
             (102.6, 102.7, 102.0, 102.1, 500), (102.1, 102.3, 101.8, 102.0, 500)]
    bars += [(102.0, 102.2, 101.9, 102.0, 500)] * 50
    return make_day(bars, date=date)


def test_default_shorts_at_open_stop_at_previous_swing_high_holds_till_315():
    drift = [(99.4 - 0.05 * k, 99.5 - 0.05 * k, 99.3 - 0.05 * k, 99.35 - 0.05 * k, 500) for k in range(60)]
    r = run_day(make_day(OPEN_RANGE + drift), CFG, prev_close=102.0, history=prior_session())
    (t,) = r.trades
    assert t.entry == 100.0 and t.entry_time.strftime("%H:%M") == "09:15"
    assert np.isclose(t.stop, 103.0 * 1.0005)  # yesterday's swing high
    assert t.swing_time.strftime("%Y-%m-%d %H:%M") == "2026-01-05 11:05"
    assert t.reason == "time" and t.exit_time.strftime("%H:%M") == "15:10"
    assert t.pct > 0 and t.r_multiple > 0


def test_tiny_gap_counts():
    r = run_day(make_day(OPEN_RANGE), GAPFILL, prev_close=100.02)
    assert len(r.trades) == 1


def test_flat_or_gap_up_open_is_not_traded():
    assert run_day(make_day(OPEN_RANGE), CFG, prev_close=100.0).status == "no_gap"
    assert run_day(make_day(OPEN_RANGE), CFG, prev_close=99.0).status == "no_gap"


def test_stop_when_gap_fills():
    fill = [(99.4, 102.5, 99.3, 102.3, 2000)]
    r = run_day(make_day(OPEN_RANGE + fill), GAPFILL, prev_close=102.0)
    (t,) = r.trades
    assert t.reason == "stop" and np.isclose(t.exit, 102.0 * 1.0005)


def test_swing_high_stop_hit():
    squeeze = [(99.4, 103.5, 99.3, 103.2, 2000)]
    r = run_day(make_day(OPEN_RANGE + squeeze), CFG, prev_close=102.0, history=prior_session())
    (t,) = r.trades
    assert t.reason == "stop" and np.isclose(t.exit, 103.0 * 1.0005)


def test_swing_high_skips_pivots_below_entry():
    # the most recent pivot (103) is below today's open (104), so the older,
    # higher pivot from the session before (106) is used
    older = prior_session(peak=106.0, date="2026-01-02")
    newer = prior_session(peak=103.0, date="2026-01-05")
    today = [(104.0, 104.3, 103.8, 104.1, 900)]
    r = run_day(make_day(today), CFG, prev_close=106.5, history=pd.concat([older, newer]))
    assert np.isclose(r.trades[0].stop, 106.0 * 1.0005)


def test_no_swing_high_above_entry_skips_day():
    r = run_day(make_day([(110.0, 110.2, 109.8, 110.0, 900)]), CFG, prev_close=111.0, history=prior_session())
    assert r.trades == [] and r.status == "skipped:no_swing_high"


def test_pct_stop():
    r = run_day(make_day(OPEN_RANGE), replace(CFG, stop="pct", stop_pct=0.003), prev_close=102.0)
    assert np.isclose(r.trades[0].stop, 100.3)


def test_range_high_stop_rejected_at_the_open():
    import pytest
    with pytest.raises(ValueError):
        run_day(make_day(OPEN_RANGE), replace(CFG, stop="range_high"), prev_close=102.0)


def test_confirm_mode_shorts_at_0930_with_range_high_stop():
    r = run_day(make_day(OPEN_RANGE), CONFIRM, prev_close=102.0)
    (t,) = r.trades
    assert t.entry == 99.4 and np.isclose(t.stop, 100.8 * 1.0005)


def test_confirm_mode_skips_when_gap_fills_in_window():
    filled = OPEN_RANGE[:2] + [(99.5, 102.5, 99.4, 102.2, 3000)]
    r = run_day(make_day(filled), CONFIRM, prev_close=102.0)
    assert r.trades == [] and r.status == "skipped:gap_filled"


def test_backtest_uses_previous_session_close():
    d2 = make_day(OPEN_RANGE, date="2026-01-06")
    days, trades = backtest(pd.concat([prior_session(), d2]), CFG)
    assert list(days["status"]) == ["skipped:no_prev_close", "traded"]
    assert len(trades) == 1 and np.isclose(trades["stop"].iloc[0], 103.0 * 1.0005)


def test_default_entry_sells_the_bounce_halfway_back_to_prior_close():
    # prior close 102, open 100 -> sell limit at 101; bar 4 bounces to 101.2
    bounce = [(99.4, 101.2, 99.3, 100.9, 900)]
    drift = [(100.9 - 0.05 * k, 101.0 - 0.05 * k, 100.8 - 0.05 * k, 100.85 - 0.05 * k, 500) for k in range(60)]
    r = run_day(make_day(OPEN_RANGE + bounce + drift), RETRACE, prev_close=102.0, history=prior_session())
    (t,) = r.trades
    assert t.entry == 101.0 and t.entry_time.strftime("%H:%M") == "09:30"
    assert np.isclose(t.stop, 103.0 * 1.0005)
    assert t.reason == "time" and t.pct > 0


def test_retrace_not_reached_by_deadline_means_no_trade():
    r = run_day(make_day(OPEN_RANGE), RETRACE, prev_close=102.0, history=prior_session())
    assert r.trades == [] and r.status == "skipped:no_retrace"


def test_break_low_entry():
    cfg = replace(CFG, entry="break_low", confirm_minutes=15)
    brk = [(99.4, 99.5, 98.9, 99.0, 900)]  # trades below the 09:15-09:30 low of 99.2
    r = run_day(make_day(OPEN_RANGE + brk), cfg, prev_close=102.0, history=prior_session())
    assert r.trades[0].entry == 99.2
