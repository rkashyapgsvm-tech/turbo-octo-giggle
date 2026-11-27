import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orb import LONG, SHORT, ORBConfig, backtest, naive_config, run_day  # noqa: E402

CFG = ORBConfig(use_day_filter=False)


def make_day(bars, date="2026-01-05", fill_to_close=True):
    """bars: list of (o, h, l, c, v) from 09:15 in 5-minute steps.
    Pads the session with quiet bars at the last close so time exits work."""
    bars = list(bars)
    if fill_to_close:
        last = bars[-1][3]
        while len(bars) < 75:
            bars.append((last, last + 0.05, last - 0.05, last, 100))
    idx = pd.date_range(f"{date} 09:15", periods=len(bars), freq="5min")
    return pd.DataFrame(bars, columns=["open", "high", "low", "close", "volume"], index=idx)


# Opening range: 100-102 (three bars), then a quiet bar inside the range
OR = [(100.5, 102, 100, 101, 1000), (101, 101.8, 100.2, 100.8, 800), (100.8, 101.5, 100.3, 101.2, 700)]
QUIET = (101.2, 101.6, 101.0, 101.4, 300)
BREAKOUT_UP = (101.5, 102.9, 101.4, 102.8, 900)  # strong body, closes near high, above buffer


def test_confirmed_breakout_enters_after_hold_and_hits_target():
    hold = (102.8, 103.2, 102.3, 103.0, 700)
    run = [(103.0, 103.6, 102.9, 103.5, 600), (103.5, 106.5, 103.4, 106.3, 900)]
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP, hold] + run), CFG)
    assert r.status == "traded"
    (t,) = r.trades
    assert t.side == LONG
    assert t.entry == 103.0  # open of the candle after the hold candle
    assert t.stop == 101.4  # breakout candle low is tighter than OR mid (101)
    assert t.reason == "target"
    assert t.r_multiple > 1.9


def test_fakeout_is_not_traded_and_locks_side():
    back_inside = (102.8, 102.9, 101.3, 101.5, 900)  # closes back under OR high
    second_try = (101.5, 103.0, 101.5, 102.9, 1200)  # would be a valid breakout again
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP, back_inside, second_try, (102.9, 103.4, 102.8, 103.3, 900)]), CFG)
    assert r.trades == []
    assert r.status == "fakeouts"
    kinds = [e["event"] for e in r.events]
    assert "fakeout" in kinds and "entry" not in kinds


def test_plain_orb_does_trade_the_same_fakeout():
    back_inside = (102.8, 102.9, 101.3, 101.5, 900)
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP, back_inside]), naive_config(CFG))
    assert len(r.trades) == 1
    assert r.trades[0].r_multiple < 0


def test_wick_through_level_is_ignored():
    wick = (101.4, 103.0, 101.3, 101.9, 2000)  # high above OR, close inside
    r = run_day(make_day(OR + [QUIET, wick]), CFG)
    assert r.trades == [] and all(e["event"] != "candidate" for e in r.events)


def test_weak_body_breakout_is_filtered():
    doji = (102.0, 103.0, 101.0, 102.3, 2000)  # closes beyond buffer but tiny body
    r = run_day(make_day(OR + [QUIET, doji]), CFG)
    assert r.trades == []
    assert any(e.get("why") == "weak_body" for e in r.events)


def test_low_volume_breakout_is_filtered():
    thin = (101.5, 102.9, 101.4, 102.8, 200)
    r = run_day(make_day(OR + [QUIET, thin]), CFG)
    assert any(e.get("why") == "low_volume" for e in r.events)
    assert r.trades == []


def test_double_fakeout_stops_the_day():
    up_back = (102.8, 102.9, 101.3, 101.5, 900)
    down = (101.5, 101.6, 99.2, 99.3, 2500)
    down_back = (99.3, 100.8, 99.2, 100.6, 900)
    later_up = (100.6, 103.0, 100.5, 102.9, 3000)
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP, up_back, down, down_back, later_up]), CFG)
    assert r.trades == []
    assert {e["side"] for e in r.events if e["event"] == "fakeout"} == {LONG, SHORT}


def test_failed_breakout_after_entry_exits_at_close():
    hold = (102.8, 103.2, 102.3, 103.0, 700)
    collapse = (103.0, 103.1, 101.6, 101.7, 900)  # closes inside the range, above stop 101.4
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP, hold, collapse]), CFG)
    (t,) = r.trades
    assert t.reason == "failed_breakout" and t.exit == 101.7


def test_day_filter_skips_narrow_range():
    r = run_day(make_day(OR + [QUIET, BREAKOUT_UP]), ORBConfig(), atr=50.0, prev_close=100.0)
    assert r.status == "skipped:or_too_narrow"


def test_backtest_on_random_walk_runs_and_filters_reduce_trades():
    rng = np.random.default_rng(7)
    frames = []
    price = 1000.0
    for d in pd.bdate_range("2026-01-01", periods=60):
        steps = rng.normal(0, 1.2, 75)
        closes = price + np.cumsum(steps)
        opens = np.r_[price, closes[:-1]]
        highs = np.maximum(opens, closes) + rng.uniform(0, 1, 75)
        lows = np.minimum(opens, closes) - rng.uniform(0, 1, 75)
        idx = pd.date_range(f"{d.date()} 09:15", periods=75, freq="5min")
        frames.append(pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes,
                                    "volume": rng.integers(500, 3000, 75)}, index=idx))
        price = closes[-1]
    df = pd.concat(frames)
    _, t_conf, ev = backtest(df, ORBConfig())
    _, t_naive, _ = backtest(df, naive_config())
    assert len(t_conf) < len(t_naive)
    assert (ev["event"] == "fakeout").any()
    assert t_conf["exit_time"].notna().all()
    assert (pd.to_datetime(t_conf["exit_time"]).dt.time <= pd.Timestamp("15:15").time()).all()


def test_load_groww_json(tmp_path):
    import json

    from orb import load_csv

    p = tmp_path / "c.json"
    p.write_text(json.dumps({"result": {"candles": [
        {"timestamp": "2026-11-20T09:15:00", "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": None},
        {"timestamp": "2026-11-20T09:20:00", "open": 1.5, "high": 2, "low": 1, "close": 1.8, "volume": 10},
    ]}}))
    df = load_csv(str(p))
    assert len(df) == 2 and df["volume"].tolist() == [0, 10]
    assert str(df.index[0]) == "2026-11-20 09:15:00"


# Mirror of the long setup, for shorts: OR 100-102, breakout below the low.
QUIET_DN = (100.8, 101.0, 100.4, 100.6, 300)
BREAKOUT_DN = (100.5, 100.6, 99.1, 99.2, 900)
HOLD_DN = (99.2, 99.7, 98.8, 99.0, 700)
RUN_DN = [(99.0, 99.1, 98.5, 98.6, 600), (98.6, 98.7, 95.5, 95.7, 900)]  # passes 2R


def test_short_hits_target_on_normal_day():
    r = run_day(make_day(OR + [QUIET_DN, BREAKOUT_DN, HOLD_DN] + RUN_DN), CFG, prev_close=100.5)
    (t,) = r.trades
    assert t.side == SHORT and t.reason == "target"


def test_gap_down_short_holds_till_315():
    # prior close 102 -> open 100.5 is a ~1.5 % gap down
    r = run_day(make_day(OR + [QUIET_DN, BREAKOUT_DN, HOLD_DN] + RUN_DN), CFG, prev_close=102.0)
    (t,) = r.trades
    assert t.side == SHORT and t.hold_to_close
    assert t.reason == "time"
    assert t.exit_time.strftime("%H:%M") == "15:10"  # last bar that closes at 15:15
    assert any(e["event"] == "gap_down" for e in r.events)


def test_gap_down_hold_can_be_switched_off():
    cfg = replace(CFG, gap_down_hold=False)
    r = run_day(make_day(OR + [QUIET_DN, BREAKOUT_DN, HOLD_DN] + RUN_DN), cfg, prev_close=102.0)
    assert r.trades[0].reason == "target"
