# Gap-Down Hold

A separate intraday strategy, independent of the Confirmed ORB. When the
market opens below the previous close, go short and hold till 15:15.

Code: `gapdown/strategy.py`. Backtest: `scripts/backtest_gapdown.py`.
Defaults assume NSE/BSE 5-minute candles, session 09:15–15:30 IST.

| Item | Rule (default) | Parameter |
|---|---|---|
| Gap-down day | Day open at least **0.25 %** below the previous session's close | `min_gap_pct`, `max_gap_pct` |
| Confirmation | Wait **15 minutes** (09:15–09:30). Skip the day if the gap has filled (09:25 candle closes at or above the previous close) | `confirm_minutes`, `require_red_confirm` |
| Entry | Short at the **open of the 09:30 candle** (`confirm_minutes=0`: short at the 09:15 open) | |
| Stop | High of the 09:15–09:30 window + 0.05 %. Alternatives: the previous close (gap filled), or no stop | `stop`, `stop_buffer_pct` |
| Target | None | |
| Exit | **Hold till 15:15**: close of the 15:10 candle, unless stopped first | `exit_time` |
| Costs | 0.03 % per side | `cost_pct_per_side` |

If a candle gaps through the stop, the fill is the candle's open (worse
than the stop). Results are reported in % of entry (net of costs) and in R
(multiples of the initial risk).

```bash
python scripts/backtest_gapdown.py data/NIFTY50.csv data/SENSEX.csv --trades
python scripts/backtest_gapdown.py data/NIFTY50.csv --confirm-minutes 0 --stop prev_close
```

Backtests aren't a guarantee of live results.
