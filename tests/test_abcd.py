import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from abcd import LONG, SHORT, ABCDConfig, backtest, filtered_config, run_day  # noqa: E402

CFG = ABCDConfig()


def path_bars(closes, vols, start=100.0, wick=0.1):
    """Candles that walk from close to close, each opening at the prior close."""
    bars, prev = [], start
    for cl, vo in zip(closes, vols):
        bars.append((prev, max(prev, cl) + wick, min(prev, cl) - wick, cl, vo))
        prev = cl
    return bars


def make_day(bars, date="2026-01-05"):
    bars = list(bars)
    last = bars[-1][3]
    while len(bars) < 75:
        bars.append((last, last + 0.05, last - 0.05, last, 100))
    idx = pd.date_range(f"{date} 09:15", periods=len(bars), freq="5min")
    return pd.DataFrame(bars, columns=["open", "high", "low", "close", "volume"], index=idx)


QUIET = [100.2, 100.0, 100.1, 99.9, 100.0, 99.8]  # A forms near 99.7
UP = [100.6, 101.4, 102.2, 103.0, 103.8]  # impulse to B ~103.9
PULL = [103.4, 102.9, 102.4, 102.2]  # ~43 % pullback, C ~102.1
RESUME = [102.9, 103.6]  # confirms C
RUN = [104.5, 105.5, 106.5, 107.5]  # CD leg
VOLS = [500] * 6 + [2000] * 5 + [600] * 4 + [1500] * 6


def mirror(closes, around=100.0):
    return [2 * around - x for x in closes]


def bullish_day(pull=PULL, vols=VOLS, run=RUN):
    closes = QUIET + UP + list(pull) + RESUME + list(run)
    return make_day(path_bars(closes, vols[: len(closes)] + [1500] * (len(closes) - len(vols))))


def test_bullish_abcd_enters_after_c_and_hits_d():
    r = run_day(bullish_day(), CFG)
    assert r.status == "traded"
    (t,) = r.trades
    assert t.side == LONG
    assert t.a < t.c < t.b
    assert 0.382 <= t.retrace <= 0.786
    assert t.target == t.c + (t.b - t.a)  # AB = CD
    assert t.stop < t.c
    assert t.reason == "target" and t.r_multiple > 1.4


def test_bearish_abcd_mirror():
    closes = mirror(QUIET + UP + PULL + RESUME + RUN)
    r = run_day(make_day(path_bars(closes, VOLS)), CFG)
    (t,) = r.trades
    assert t.side == SHORT
    assert t.a > t.c > t.b
    assert t.target == t.c - (t.a - t.b)
    assert t.reason == "target"


def test_pivots_are_confirmed_after_they_print():
    r = run_day(bullish_day(), CFG)
    assert all(p.confirmed > p.idx for p in r.pivots)
    c_pivot = next(p for p in r.pivots if p.price == r.trades[0].c)
    # entry is the open of the bar AFTER the bar that confirmed C
    assert r.trades[0].entry_time == pd.Timestamp("2026-01-05 09:15") + pd.Timedelta(minutes=5 * (c_pivot.confirmed + 1))


def test_deep_pullback_below_a_is_not_a_continuation():
    deep = [103.0, 102.0, 101.0, 100.0, 99.4]  # through A
    r = run_day(bullish_day(pull=deep), CFG)
    assert r.trades == []
    assert any(e.get("why") == "deep_pullback" for e in r.events)


def test_defaults_have_filters_off_and_cutoff_at_1330():
    assert not CFG.use_vwap and not CFG.use_volume and CFG.min_rr == 0.0
    assert CFG.last_entry_time.strftime("%H:%M") == "13:30"


def test_heavy_volume_pullback_is_filtered_when_filters_on():
    vols = [500] * 6 + [1000] * 5 + [3000] * 4 + [1500] * 6
    r = run_day(bullish_day(vols=vols), filtered_config(CFG))
    assert r.trades == []
    assert any(e.get("why") == "heavy_pullback" for e in r.events)
    # the default (filters off) trades the same day
    assert len(run_day(bullish_day(vols=vols), CFG).trades) == 1


def test_setup_after_cutoff_is_not_traded():
    late = make_day(path_bars(QUIET + UP + PULL + RESUME + RUN, VOLS), date="2026-01-05")
    late.index = late.index + pd.Timedelta(hours=3, minutes=30)  # C now confirms after 13:30
    late = late[late.index.time <= pd.Timestamp("15:25").time()]
    r = run_day(late, CFG)
    assert r.trades == [] and any(e["event"] == "setup" for e in r.events)


def test_failed_continuation_is_stopped_below_c():
    fail = [102.6, 101.5, 100.8, 100.5]
    r = run_day(bullish_day(run=fail), CFG)
    (t,) = r.trades
    assert t.reason == "stop" and t.exit <= t.stop + 1e-9 and t.r_multiple < -0.9


def test_b_break_mode_waits_for_close_above_b():
    cfg = replace(CFG, entry_mode="b_break", min_rr=0.5)
    r = run_day(bullish_day(), cfg)
    (t,) = r.trades
    trigger = r.trades[0].entry_time - pd.Timedelta(minutes=5)
    day = bullish_day()
    assert day.loc[trigger, "close"] > t.b
    # the c_confirm entry is earlier and cheaper
    assert t.entry > run_day(bullish_day(), CFG).trades[0].entry


def test_backtest_on_random_walk_runs_and_respects_session():
    rng = np.random.default_rng(11)
    frames, price = [], 1000.0
    for d in pd.bdate_range("2026-01-01", periods=40):
        drift = rng.choice([-0.4, 0.4])
        closes = price + np.cumsum(rng.normal(drift, 1.5, 75))
        opens = np.r_[price, closes[:-1]]
        idx = pd.date_range(f"{d.date()} 09:15", periods=75, freq="5min")
        frames.append(pd.DataFrame({
            "open": opens, "close": closes,
            "high": np.maximum(opens, closes) + rng.uniform(0, 1, 75),
            "low": np.minimum(opens, closes) - rng.uniform(0, 1, 75),
            "volume": rng.integers(500, 3000, 75)}, index=idx))
        price = closes[-1]
    df = pd.concat(frames)
    days, trades, events = backtest(df, CFG)
    _, strict, _ = backtest(df, filtered_config(CFG))
    assert len(days) == 40
    assert len(trades) > 0 and len(strict) <= len(trades)
    times = pd.to_datetime(trades["exit_time"]).dt.time
    assert (times <= pd.Timestamp("15:15").time()).all()
    assert (pd.to_datetime(trades["entry_time"]).dt.time >= pd.Timestamp("09:45").time()).all()
    assert trades.groupby("date").size().max() <= CFG.max_trades_per_day
