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


def test_shorts_after_confirm_and_holds_till_315():
    drift = [(99.4 - 0.05 * k, 99.5 - 0.05 * k, 99.3 - 0.05 * k, 99.35 - 0.05 * k, 500) for k in range(60)]
    r = run_day(make_day(OPEN_RANGE + drift), CFG, prev_close=102.0)
    (t,) = r.trades
    assert t.entry == 99.4  # open of the 09:30 bar
    assert np.isclose(t.stop, 100.8 * 1.0005)
    assert t.reason == "time" and t.exit_time.strftime("%H:%M") == "15:10"
    assert t.pct > 0 and t.r_multiple > 0


def test_stop_hit_at_range_high():
    squeeze = [(99.4, 101.5, 99.3, 101.2, 2000)]
    r = run_day(make_day(OPEN_RANGE + squeeze), CFG, prev_close=102.0)
    (t,) = r.trades
    assert t.reason == "stop" and t.r_multiple < -0.9


def test_no_trade_without_gap_down():
    r = run_day(make_day(OPEN_RANGE), CFG, prev_close=100.1)
    assert r.trades == [] and r.status == "no_gap"


def test_no_trade_when_gap_fills_in_confirm_window():
    filled = OPEN_RANGE[:2] + [(99.5, 102.5, 99.4, 102.2, 3000)]
    r = run_day(make_day(filled), CFG, prev_close=102.0)
    assert r.trades == [] and r.status == "skipped:gap_filled"


def test_confirm_zero_shorts_at_the_open():
    r = run_day(make_day(OPEN_RANGE), replace(CFG, confirm_minutes=0), prev_close=102.0)
    assert r.trades[0].entry == 100.0


def test_backtest_uses_previous_session_close():
    d1 = make_day([(101.0, 102.2, 100.9, 102.0, 1000)], date="2026-01-05")
    d2 = make_day(OPEN_RANGE, date="2026-01-06")
    days, trades = backtest(pd.concat([d1, d2]), CFG)
    assert list(days["status"]) == ["skipped:no_prev_close", "traded"]
    assert len(trades) == 1
