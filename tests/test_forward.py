import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "forward_abcd.py"
sys.path.insert(0, str(ROOT / "tests"))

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
    r = fwd(out, "ingest", "--symbol", "TCS", str(f))
    assert r.returncode == 0, r.stderr
    stored = pd.read_csv(out / "candles" / "TCS.csv")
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
