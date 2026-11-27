# Gap-Down Hold

A separate intraday strategy, independent of the Confirmed ORB. When the
market opens below the previous close, go short and hold till 15:15.

Code: `gapdown/strategy.py`. Backtest: `scripts/backtest_gapdown.py`.
Defaults assume NSE/BSE 5-minute candles, session 09:15–15:30 IST.

| Item | Rule (default) | Parameter |
|---|---|---|
| Gap-down day | **Any** open below the previous session's close | `min_gap_pct` (0), `max_gap_pct` |
| Entry | Short at the **09:15 open** | `confirm_minutes` (0) |
| Stop | **Previous swing high** + 0.05 %: the most recent 5-min pivot high (high above the 2 candles each side) formed before 09:15 that is above the entry price, searched over the last 5 sessions. No such swing high → no trade. Alternatives: the gap fills (`prev_close`), a fixed % above entry (`pct`), or none | `stop`, `swing_bars`, `swing_lookback_days`, `stop_buffer_pct`, `stop_pct` |
| Target | None | |
| Exit | **Hold till 15:15**: close of the 15:10 candle, unless stopped first | `exit_time` |
| Costs | 0.03 % per side | `cost_pct_per_side` |

Optional confirmation mode: `confirm_minutes=15` waits till 09:30, skips the
day if the gap has already filled, and shorts at the 09:30 open. Only in
this mode can the stop be the high of the waiting window (`stop="range_high"`);
at the open that high isn't known yet, so it is refused.

If a candle gaps through the stop, the fill is the candle's open (worse
than the stop). Results are reported in % of entry (net of costs) and in R
(multiples of the initial risk).

```bash
python scripts/backtest_gapdown.py data/NIFTY50.csv data/SENSEX.csv --trades
python scripts/backtest_gapdown.py data/NIFTY50.csv --swing-bars 5
```

Backtests aren't a guarantee of live results.
