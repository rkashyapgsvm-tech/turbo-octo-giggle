"""Run the strategy over many sessions and summarise the results."""

from __future__ import annotations

import json
from dataclasses import asdict

import numpy as np
import pandas as pd

from .config import ORBConfig
from .strategy import daily_context, run_day


def load_csv(path: str) -> pd.DataFrame:
    """Load candles from a CSV (timestamp column as ISO string or epoch s/ms,
    plus OHLCV), a Groww-style JSON file ({"result": {"candles": [...]}},
    {"candles": [...]}, or a bare list of candle objects), or a FYERS
    get_chart_data response ({"s": "ok", "candles": [[epoch, o, h, l, c, v], ...]})."""
    with open(path) as f:
        head = f.read(64).lstrip()
    if str(path).lower().endswith(".json") or head[:1] in ("{", "["):  # tool results are saved as .txt
        with open(path) as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            raw = raw.get("result", raw).get("candles", raw)
        if raw and isinstance(raw[0], list):  # FYERS: [[epoch_s, o, h, l, c, v], ...]
            df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
        else:
            df = pd.DataFrame(raw)
    else:
        df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    ts_col = next(c for c in ("timestamp", "datetime", "date", "time") if c in df.columns)
    ts = df[ts_col]
    if pd.api.types.is_numeric_dtype(ts):
        unit = "ms" if ts.max() > 1e11 else "s"
        idx = pd.to_datetime(ts, unit=unit, utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    else:
        idx = pd.to_datetime(ts)
        if idx.dt.tz is not None:
            idx = idx.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    df.index = pd.DatetimeIndex(idx)
    if "volume" not in df.columns:
        df["volume"] = 0.0
    df["volume"] = df["volume"].fillna(0)
    return df[["open", "high", "low", "close", "volume"]].astype(float).sort_index()


def backtest(df: pd.DataFrame, cfg: ORBConfig | None = None):
    cfg = cfg or ORBConfig()
    ctx = daily_context(df, cfg)
    days, trades, events = [], [], []
    for d, day in df.groupby(df.index.date):
        atr = ctx.at[d, "atr"] if d in ctx.index else np.nan
        pc = ctx.at[d, "prev_close"] if d in ctx.index else np.nan
        r = run_day(day, cfg, atr=atr, prev_close=pc)
        days.append({"date": d, "status": r.status, "or_high": r.or_high, "or_low": r.or_low})
        trades += [asdict(t) for t in r.trades]
        events += r.events
    return pd.DataFrame(days), pd.DataFrame(trades), pd.DataFrame(events)


def summarize(trades: pd.DataFrame, days: pd.DataFrame | None = None) -> dict:
    out: dict = {"trades": len(trades)}
    if days is not None:
        out["sessions"] = len(days)
    if trades.empty:
        return out
    r = trades["r_multiple"]
    wins, losses = r[r > 0], r[r <= 0]
    eq = r.cumsum()
    out.update(
        win_rate=round(len(wins) / len(r), 3),
        avg_r=round(r.mean(), 3),
        total_r=round(r.sum(), 2),
        profit_factor=round(wins.sum() / -losses.sum(), 2) if losses.sum() < 0 else float("inf"),
        max_drawdown_r=round((eq.cummax().clip(lower=0) - eq).max(), 2),
        max_losing_streak=int(_max_streak(r <= 0)),
        exits=trades["reason"].value_counts().to_dict(),
    )
    return out


def _max_streak(mask: pd.Series) -> int:
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best
