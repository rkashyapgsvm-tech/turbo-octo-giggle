import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gapdown import GapDownConfig, backtest, run_day  # noqa: E402

CFG = GapDownConfig()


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


def test_default_shorts_any_gap_down_at_the_open_and_holds_till_315():
    drift = [(99.4 - 0.05 * k, 99.5 - 0.05 * k, 99.3 - 0.05 * k, 99.35 - 0.05 * k, 500) for k in range(60)]
    r = run_day(make_day(OPEN_RANGE + drift), CFG, prev_close=102.0)
    (t,) = r.trades
    assert t.entry == 100.0 and t.entry_time.strftime("%H:%M") == "09:15"
    assert np.isclose(t.stop, 102.0 * 1.0005)  # gap fills
    assert t.reason == "time" and t.exit_time.strftime("%H:%M") == "15:10"
    assert t.pct > 0 and t.r_multiple > 0


def test_tiny_gap_counts():
    r = run_day(make_day(OPEN_RANGE), CFG, prev_close=100.02)
    assert len(r.trades) == 1


def test_flat_or_gap_up_open_is_not_traded():
    assert run_day(make_day(OPEN_RANGE), CFG, prev_close=100.0).status == "no_gap"
    assert run_day(make_day(OPEN_RANGE), CFG, prev_close=99.0).status == "no_gap"


def test_stop_when_gap_fills():
    fill = [(99.4, 102.5, 99.3, 102.3, 2000)]
    r = run_day(make_day(OPEN_RANGE + fill), CFG, prev_close=102.0)
    (t,) = r.trades
    assert t.reason == "stop" and np.isclose(t.exit, 102.0 * 1.0005)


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
    d1 = make_day([(101.0, 102.2, 100.9, 102.0, 1000)], date="2026-01-05")
    d2 = make_day(OPEN_RANGE, date="2026-01-06")
    days, trades = backtest(pd.concat([d1, d2]), CFG)
    assert list(days["status"]) == ["skipped:no_prev_close", "traded"]
    assert len(trades) == 1
