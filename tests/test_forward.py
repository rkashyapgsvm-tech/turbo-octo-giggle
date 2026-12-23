import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "forward_abcd.py"
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from test_abcd import PULL, QUIET, RESUME, RUN, UP, VOLS, make_day, path_bars  # noqa: E402


def fwd(tmp, *args):
    env = {**os.environ, "ABCD_FORWARD_DIR": str(tmp)}
    return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True)


def groww_json(path, df):
    rows = [{"timestamp": t.strftime("%Y-%m-%dT%H:%M:%S"), **r} for t, r in df.iterrows()]
    path.write_text(json.dumps({"result": {"candles": rows}}))


def abcd_day(date):
    return make_day(path_bars(QUIET + UP + PULL + RESUME + RUN, VOLS), date=date)


def test_forward_flow_freezes_params_and_only_counts_complete_sessions_after_start(tmp_path):
    out = tmp_path / "fwd"
    assert fwd(out, "init", "--start", "2026-12-01").returncode == 0
    assert fwd(out, "init", "--start", "2026-12-02").returncode != 0  # frozen
    before = abcd_day("2026-11-30")  # before start: ignored
    full = abcd_day("2026-12-01")
    partial = abcd_day("2026-12-02")
    partial = partial[partial.index.time <= pd.Timestamp("12:00").time()]  # session still in progress
    f = tmp_path / "c.json"
    groww_json(f, pd.concat([before, full, partial]))
    r = fwd(out, "ingest", "--symbol", "NIFTY", str(f))
    assert r.returncode == 0, r.stderr
    stored = pd.read_csv(out / "candles" / "NIFTY.csv")
    assert stored["timestamp"].min().startswith("2026-12-01")
    r = fwd(out, "run")
    assert r.returncode == 0, r.stderr
    ledger = pd.read_csv(out / "ledger.csv")
    assert list(ledger["date"]) == ["2026-12-01"]  # the in-progress day is not evaluated
    assert ledger["reason"].iloc[0] == "target"
    report = (out / "REPORT.md").read_text()
    assert "Too early" in report and "Warning" not in report


def test_report_warns_when_strategy_code_changed_after_freeze(tmp_path):
    out = tmp_path / "fwd"
    fwd(out, "init", "--start", "2026-12-01")
    cfg = json.loads((out / "config.json").read_text())
    cfg["code_fingerprint"] = "0" * 16
    (out / "config.json").write_text(json.dumps(cfg))
    r = fwd(out, "run")
    assert "Warning" in (out / "REPORT.md").read_text(), r.stderr


def test_frozen_params_survive_default_changes(tmp_path):
    out = tmp_path / "fwd"
    fwd(out, "init", "--start", "2026-12-01")
    cfg = json.loads((out / "config.json").read_text())
    assert cfg["params"]["last_entry_time"] == "13:30" and cfg["params"]["use_vwap"] is False
    sys.path.insert(0, str(ROOT / "scripts"))
    import forward_abcd

    restored = forward_abcd.cfg_from_dict(cfg["params"])
    from abcd import ABCDConfig

    assert restored == ABCDConfig()


def test_ingest_reads_fyers_format_and_drops_pre_open_bars(tmp_path):
    out = tmp_path / "fyers"
    fwd(out, "init", "--start", "2026-12-01")
    day = abcd_day("2026-12-01")
    pre = pd.DataFrame([[100.0, 100.1, 99.9, 100.0, 5]], columns=day.columns,
                       index=[pd.Timestamp("2026-12-01 09:10")])
    day = pd.concat([pre, day])
    ist = day.index.tz_localize("Asia/Kolkata")
    rows = [[int(t.timestamp()), *r] for t, r in zip(ist, day.itertuples(index=False))]
    f = tmp_path / "fyers-tool-result.txt"  # how the fetch tool saves large results
    f.write_text(json.dumps({"s": "ok", "candles": rows}))
    r = fwd(out, "ingest", "--symbol", "SENSEX", str(f))
    assert r.returncode == 0, r.stderr
    stored = pd.read_csv(out / "candles" / "SENSEX.csv")
    assert stored["timestamp"].iloc[0] == "2026-12-01T09:15:00" and len(stored) == 75
    assert fwd(out, "ingest", "--symbol", "RELIANCE", str(f)).returncode != 0  # not in the test
    fwd(out, "run")
    assert list(pd.read_csv(out / "ledger.csv")["reason"]) == ["target"]


ORB_SCRIPT = ROOT / "scripts" / "forward_orb.py"


def orb_fwd(tmp, *args):
    env = {**os.environ, "ABCD_FORWARD_DIR": str(tmp / "fwd"), "ORB_FORWARD_DIR": str(tmp / "orb")}
    return subprocess.run([sys.executable, str(ORB_SCRIPT), *args], env=env, capture_output=True, text=True)


def test_orb_forward_uses_shared_candles_and_seeded_atr(tmp_path):
    # 20 quiet seed sessions before the start, then one forward session with a clean breakout
    seed_days = pd.bdate_range("2026-11-02", periods=20)
    seed = pd.concat([make_day(path_bars(QUIET * 4, [1000] * 40), date=d.strftime("%Y-%m-%d")) for d in seed_days])
    seed_file = tmp_path / "seed.json"
    groww_json(seed_file, seed)
    assert orb_fwd(tmp_path, "init", "--start", "2026-12-01", "--seed", f"NIFTY={seed_file}").returncode != 0  # SENSEX missing
    r = orb_fwd(tmp_path, "init", "--start", "2026-12-01", "--seed", f"NIFTY={seed_file}", "--seed", f"SENSEX={seed_file}")
    assert r.returncode == 0, r.stderr
    assert json.loads((tmp_path / "orb" / "config.json").read_text())["params"]["min_volume_mult"] == 0.0
    fwd(tmp_path / "fwd", "init", "--start", "2026-12-01")
    f = tmp_path / "c.json"
    groww_json(f, abcd_day("2026-12-01"))
    fwd(tmp_path / "fwd", "ingest", "--symbol", "NIFTY", str(f))
    r = orb_fwd(tmp_path, "run")
    assert r.returncode == 0, r.stderr
    report = (tmp_path / "orb" / "REPORT.md").read_text()
    assert "Confirmed ORB forward test" in report and "NIFTY 1" in report and "Warning" not in report
    sys.path.insert(0, str(ROOT / "scripts"))
    os.environ["ORB_FORWARD_DIR"] = str(tmp_path / "orb")
    try:
        import importlib
        import forward_orb
        importlib.reload(forward_orb)
        from orb import ORBConfig
        day = abcd_day("2026-12-01")
        ctx = forward_orb.context("NIFTY", day, ORBConfig())
        assert ctx["atr"].notna().iloc[-1]  # the first forward day already has a daily ATR
    finally:
        del os.environ["ORB_FORWARD_DIR"]


def test_abcd_pairs_same_signal_on_both_indices_into_one_trade():
    import forward_abcd as fa
    from abcd import summarize
    led = pd.DataFrame([
        {"symbol": "NIFTY", "date": "2026-12-01", "side": -1, "entry_time": "2026-12-01 11:00:00",
         "exit_time": "2026-12-01 12:00:00", "reason": "stop", "r_multiple": -1.2},
        {"symbol": "SENSEX", "date": "2026-12-01", "side": -1, "entry_time": "2026-12-01 11:10:00",
         "exit_time": "2026-12-01 12:05:00", "reason": "target", "r_multiple": 2.0},
        {"symbol": "SENSEX", "date": "2026-12-01", "side": -1, "entry_time": "2026-12-01 13:00:00",
         "exit_time": "2026-12-01 13:30:00", "reason": "stop", "r_multiple": -1.0},   # too late to pair
        {"symbol": "NIFTY", "date": "2026-12-02", "side": 1, "entry_time": "2026-12-02 10:00:00",
         "exit_time": "2026-12-02 11:00:00", "reason": "time", "r_multiple": 0.5},
        {"symbol": "SENSEX", "date": "2026-12-02", "side": -1, "entry_time": "2026-12-02 10:00:00",
         "exit_time": "2026-12-02 11:00:00", "reason": "time", "r_multiple": 0.3},     # other side
    ])
    c = fa.combine_pairs(led)
    assert list(c["legs"]) == [2, 1, 1, 1]
    assert c["r_multiple"].iloc[0] == pytest.approx(0.4)
    assert c["symbol"].iloc[0] == "NIFTY + SENSEX" and c["reason"].iloc[0] == "stop/target"


def test_paired_backtest_reference_matches_backtest_trades():
    import forward_abcd as fa
    from abcd import summarize
    data = ROOT / "data"
    legs = pd.concat([pd.read_csv(data / f"{s}_fyers_abcd_trades.csv").assign(symbol=s) for s in ("NIFTY", "SENSEX")],
                     ignore_index=True)
    s = summarize(fa.combine_pairs(legs))
    ref = fa.IN_SAMPLE_PAIRED
    assert s["trades"] == ref["trades"] and s["win_rate"] == pytest.approx(ref["win_rate"], abs=5e-4)
    assert s["avg_r"] == pytest.approx(ref["avg_r"], abs=5e-4)
    assert s["max_drawdown_r"] == pytest.approx(ref["max_drawdown_r"], abs=5e-3)
