import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gapdown import GapDownConfig, backtest, run_day  # noqa: E402

CFG = GapDownConfig(entry="open")  # most tests exercise the 09:15-open entry
RETRACE = GapDownConfig(entry="retrace")
AT918 = GapDownConfig()  # default: short at 09:18
GU_BREAK = replace(CFG, gapup_entry="break", gapup_stop="prev_close")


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


def test_big_gap_up_is_not_traded():
    assert run_day(make_day(OPEN_RANGE), CFG, prev_close=99.0).status == "no_gap"  # +1 % gap up


def test_gap_up_short_can_be_switched_off():
    cfg = replace(CFG, gapup_short=False)
    assert run_day(make_day(OPEN_RANGE), cfg, prev_close=100.0).status == "no_gap"


# ---- small gap up: short the break of the previous swing low ----------------

def gapup_history():
    """Yesterday closes at 100 with an intact swing low at 99.5 in the afternoon."""
    bars = [(100.0, 100.2, 99.9, 100.0, 500)] * 50
    bars += [(100.0, 100.1, 99.8, 99.9, 500), (99.9, 100.0, 99.7, 99.8, 500),
             (99.8, 99.9, 99.5, 99.7, 500),  # swing low 99.5
             (99.7, 99.9, 99.6, 99.8, 500), (99.8, 100.0, 99.7, 99.9, 500)]
    bars += [(99.9, 100.1, 99.8, 100.0, 500)] * 20
    return make_day(bars, date="2026-01-05")


GAPUP_OPEN = [(100.15, 100.3, 100.0, 100.1, 900), (100.1, 100.2, 99.7, 99.75, 900),
              (99.75, 99.8, 99.3, 99.35, 1200)]  # breaks 99.5 on the third bar


def test_small_gap_up_shorts_break_of_previous_swing_low_stop_prev_close():
    drift = [(99.35 - 0.02 * k, 99.4 - 0.02 * k, 99.3 - 0.02 * k, 99.33 - 0.02 * k, 500) for k in range(60)]
    r = run_day(make_day(GAPUP_OPEN + drift), GU_BREAK, prev_close=100.0, history=gapup_history())
    (t,) = r.trades
    assert t.setup == "gap_up"
    assert t.entry == 99.5 and t.entry_time.strftime("%H:%M") == "09:25"
    assert np.isclose(t.stop, 100.0 * 1.0005)
    assert t.reason == "time" and t.pct > 0


def test_small_gap_up_stopped_at_prev_close():
    squeeze = [(99.35, 100.2, 99.3, 100.1, 1500)]
    r = run_day(make_day(GAPUP_OPEN + squeeze), GU_BREAK, prev_close=100.0, history=gapup_history())
    (t,) = r.trades
    assert t.reason == "stop" and np.isclose(t.exit, 100.05)


def test_small_gap_up_no_break_no_trade():
    hold = [(100.15, 100.3, 100.0, 100.1, 900)] * 3
    r = run_day(make_day(hold), GU_BREAK, prev_close=100.0, history=gapup_history())
    assert r.trades == [] and r.status == "skipped:no_swing_low_break"


def test_broken_swing_low_is_not_reused():
    # yesterday's 99.5 swing low was broken later in the day by a new swing
    # low at 99.2, so today's level is 99.2, which today's 99.3 low doesn't break
    h = gapup_history()
    h.iloc[59, h.columns.get_loc("low")] = 99.2
    r = run_day(make_day(GAPUP_OPEN), GU_BREAK, prev_close=100.0, history=h)
    assert r.trades == []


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


def test_one_minute_data_resolves_entry_bar_with_stop_touched_first():
    # 09:15 bar opens above the stop (gap up), then falls through the swing
    # low: on 5-min data alone it counts as stopped; 1-min data shows the
    # high came first, so the trade stays open.
    first = (100.15, 100.3, 99.4, 99.45, 900)  # breaks 99.5 in the same bar
    day = make_day([first])
    fine = pd.DataFrame(
        [(100.15, 100.3, 100.1, 100.2, 1), (100.2, 100.2, 99.9, 99.95, 1), (99.95, 99.96, 99.7, 99.75, 1),
         (99.75, 99.8, 99.4, 99.45, 1), (99.45, 99.5, 99.4, 99.45, 1)],
        columns=["open", "high", "low", "close", "volume"],
        index=pd.date_range("2026-01-06 09:15", periods=5, freq="1min"))
    coarse = run_day(day, GU_BREAK, prev_close=100.0, history=gapup_history())
    fine_r = run_day(day, GU_BREAK, prev_close=100.0, history=gapup_history(), fine=fine)
    assert coarse.trades[0].reason == "stop"
    assert fine_r.trades[0].reason == "time"


def test_small_gap_up_default_shorts_rejected_retest_with_stop_at_bounce_high():
    retest = [(99.35, 99.55, 99.3, 99.4, 900)]  # back up to 99.5, closes below it
    drift = [(99.4 - 0.02 * k, 99.45 - 0.02 * k, 99.35 - 0.02 * k, 99.38 - 0.02 * k, 500) for k in range(60)]
    r = run_day(make_day(GAPUP_OPEN + retest + drift), CFG, prev_close=100.0, history=gapup_history())
    (t,) = r.trades
    assert t.setup == "gap_up"
    assert t.entry_time.strftime("%H:%M") == "09:35" and t.entry == 99.4  # next candle's open
    assert np.isclose(t.stop, 99.55 * 1.0005)  # high of the bounce
    assert t.reason == "time" and t.pct > 0


def test_retest_that_closes_above_the_level_is_not_a_rejection_yet():
    reclaim = [(99.35, 99.7, 99.3, 99.65, 900)]  # closes back above 99.5
    reject = [(99.65, 99.8, 99.45, 99.48, 900)]  # touches, closes below -> entry next bar
    tail = [(99.48, 99.5, 99.3, 99.35, 500)]
    r = run_day(make_day(GAPUP_OPEN + reclaim + reject + tail), CFG, prev_close=100.0, history=gapup_history())
    (t,) = r.trades
    assert t.entry_time.strftime("%H:%M") == "09:40" and t.entry == 99.48
    assert np.isclose(t.stop, 99.8 * 1.0005)


def test_retest_limit_entry_with_prev_close_stop():
    cfg = replace(CFG, gapup_entry="retest_limit", gapup_stop="prev_close")
    retest = [(99.35, 99.55, 99.3, 99.4, 900)]
    r = run_day(make_day(GAPUP_OPEN + retest), cfg, prev_close=100.0, history=gapup_history())
    (t,) = r.trades
    assert t.entry == 99.5 and t.entry_time.strftime("%H:%M") == "09:30" and np.isclose(t.stop, 100.05)


def test_small_gap_up_no_retest_no_trade():
    down = [(99.35 - 0.05 * k, 99.4 - 0.05 * k, 99.2 - 0.05 * k, 99.25 - 0.05 * k, 500) for k in range(60)]
    r = run_day(make_day(GAPUP_OPEN + down), CFG, prev_close=100.0, history=gapup_history())
    assert r.trades == [] and r.status == "skipped:no_retest"


def one_min(date, rows, start="09:15"):
    return pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"],
                        index=pd.date_range(f"{date} {start}", periods=len(rows), freq="1min"))


def test_default_gap_down_entry_is_the_0918_one_minute_open():
    drift = [(99.4 - 0.05 * k, 99.5 - 0.05 * k, 99.3 - 0.05 * k, 99.35 - 0.05 * k, 500) for k in range(60)]
    day = make_day(OPEN_RANGE + drift)
    # 09:15-09:19: the 09:15 5-min high (100.8) prints at 09:16, before entry
    fine = one_min("2026-01-06", [(100.0, 100.2, 99.9, 100.1, 1), (100.1, 100.8, 100.0, 100.5, 1),
                                  (100.5, 100.6, 99.9, 100.0, 1), (99.9, 100.0, 99.6, 99.7, 1),
                                  (99.7, 99.9, 99.6, 99.8, 1)])
    r = run_day(day, AT918, prev_close=102.0, history=prior_session(), fine=fine)
    (t,) = r.trades
    assert t.entry == 99.7 and t.entry_time.strftime("%H:%M") == "09:18"  # 09:18 close
    assert np.isclose(t.stop, 103.0 * 1.0005)
    assert t.reason == "time" and t.pct > 0


def test_0918_entry_stop_inside_the_entry_bar_uses_minutes_after_entry():
    day = make_day(OPEN_RANGE)
    fine = one_min("2026-01-06", [(100.0, 100.2, 99.9, 100.1, 1), (100.1, 100.3, 100.0, 100.2, 1),
                                  (100.2, 100.3, 99.9, 100.0, 1), (99.9, 100.0, 99.8, 99.9, 1),
                                  (99.9, 103.2, 99.9, 103.1, 1)])  # 09:19 spikes through the stop
    r = run_day(day, AT918, prev_close=102.0, history=prior_session(), fine=fine)
    (t,) = r.trades
    assert t.reason == "stop" and t.exit_time.strftime("%H:%M") == "09:19"


def test_0918_entry_includes_days_whose_gap_filled_by_then():
    day = make_day(OPEN_RANGE)
    fine = one_min("2026-01-06", [(100.0, 101.0, 99.9, 100.9, 1), (100.9, 101.8, 100.8, 101.7, 1),
                                  (101.7, 102.3, 101.6, 102.2, 1), (102.2, 102.4, 102.0, 102.1, 1)])
    r = run_day(day, AT918, prev_close=102.0, history=prior_session(), fine=fine)
    (t,) = r.trades
    assert t.entry == 102.1 and np.isclose(t.stop, 103.0 * 1.0005)


def test_0918_entry_can_still_skip_filled_gaps_when_asked():
    day = make_day(OPEN_RANGE)
    fine = one_min("2026-01-06", [(100.0, 101.0, 99.9, 100.9, 1), (100.9, 101.8, 100.8, 101.7, 1),
                                  (101.7, 102.3, 101.6, 102.2, 1), (102.2, 102.4, 102.0, 102.1, 1)])
    cfg = replace(AT918, entry_at_skip_filled=True)
    r = run_day(day, cfg, prev_close=102.0, history=prior_session(), fine=fine)
    assert r.trades == [] and r.status == "skipped:gap_filled"


def test_0918_close_entry_ignores_the_0918_candle_high_for_the_stop():
    day = make_day(OPEN_RANGE)
    fine = one_min("2026-01-06", [(100.0, 100.2, 99.9, 100.1, 1), (100.1, 100.3, 100.0, 100.2, 1),
                                  (100.2, 100.3, 99.9, 100.0, 1), (99.9, 103.5, 99.8, 99.9, 1),  # 09:18 spike before the close
                                  (99.9, 100.0, 99.8, 99.9, 1)])
    r = run_day(day, AT918, prev_close=102.0, history=prior_session(), fine=fine)
    assert r.trades[0].reason == "time"


def test_0918_entry_needs_one_minute_data():
    r = run_day(make_day(OPEN_RANGE), AT918, prev_close=102.0, history=prior_session())
    assert r.trades == [] and r.status == "skipped:no_1min_data"
