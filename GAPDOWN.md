# Gap-Down Hold (+ small gap-up short)

A separate intraday strategy, independent of the Confirmed ORB. When the
market opens below the previous close, go short and hold till 15:15.

Code: `gapdown/strategy.py`. Backtest: `scripts/backtest_gapdown.py`.
Defaults assume NSE/BSE 5-minute candles, session 09:15–15:30 IST.

| Item | Rule (default) | Parameter |
|---|---|---|
| Gap-down day | **Any** open below the previous session's close | `min_gap_pct` (0), `max_gap_pct` |
| Entry | Short at the **close of the 09:18 1-minute candle** (needs 1-minute data). **Skip the day** if the 09:18 close is at or above the previous close (gap already filled). The stop is watched from 09:19. Alternatives: the 09:18 open (`entry_at_price="open"`), include filled gaps (`entry_at_skip_filled=False`), sell the bounce halfway back up the gap by 11:00 (`retrace`), the 09:15 open (`open`), a break of the first candles' low (`break_low`) | `entry`, `entry_at`, `entry_at_price`, `entry_at_skip_filled` |
| Stop | **Previous swing high** + 0.05 %: the most recent 5-min pivot high (high above the 2 candles each side) formed before 09:15 that is above the entry price, searched over the last 5 sessions. No such swing high → no trade. Alternatives: the gap fills (`prev_close`), a fixed % above entry (`pct`), or none | `stop`, `swing_bars`, `swing_lookback_days`, `stop_buffer_pct`, `stop_pct` |
| Target | None | |
| Exit | **Hold till 15:15**: close of the 15:10 candle, unless stopped first | `exit_time` |
| Costs | 0.03 % per side | `cost_pct_per_side` |

### Second setup: small gap up

| Item | Rule (default) | Parameter |
|---|---|---|
| Day | Open **0–0.5 %** above the previous close | `gapup_short`, `gapup_max_pct` |
| Entry | Short the **rejected retest of the previous swing low**. The swing low is the most recent 5-min pivot low (low below the 2 candles each side) that is still intact and below the previous close. After a candle breaks it, wait for the bounce: a later candle that trades back up to the level and **closes back below it**. Short the next candle's open, by **11:00**. No rejection → no trade. Also: `retest_limit` (sell limit at the level) and `break` (sell the break) | `gapup_entry`, `swing_low_bars`, `entry_deadline` |
| Stop | **High of the bounce** (highest high from the candle after the break through the rejection candle) + 0.05 %. Alternative: previous day's close (`prev_close`) | `gapup_stop`, `stop_buffer_pct` |
| Exit | Hold till 15:15 unless stopped | `exit_time` |

Only swing lows below the previous close count, so the gap has to fill
before this setup can trigger. The bounce high is only known once the
rejection candle closes, which is why the entry is the next candle's open
rather than a limit at the level.

Optional confirmation mode (with `entry="open"`): `confirm_minutes=15` waits till 09:30, skips the
day if the gap has already filled, and shorts at the 09:30 open. Only in
this mode can the stop be the high of the waiting window (`stop="range_high"`);
at the open that high isn't known yet, so it is refused.

Entry history (gap-down trades only, 28 Sep – 27 Nov 2026, 1-min fills):
09:15 open: Nifty +0.69 %, Sensex +0.53 %, Bank Nifty −3.82 %; bounce 50 % by
11:00: +0.40 %, +1.47 %, −3.53 %; 09:18 (current): −0.59 %, −1.06 %, −2.88 %.
09:18 open, filled gaps skipped: −0.59 %, −1.06 %, −2.88 %; 09:18 close, filled
gaps included: −0.09 %, −1.31 %, −3.84 %; 09:18 close, filled gaps skipped
(current): +0.43 %, −1.07 %, −2.78 %. The 9 filled-gap trades
all lost (−1.82 % together). These entries were chosen by the user, not by
these results.

If the stop is touched on the entry candle itself, the backtest assumes the
stop was hit (conservative), unless 1-minute candles are given
(`backtest(df, cfg, fine=df_1m)` / `--fine`): then it checks whether the stop
came after the fill. If a candle gaps through the stop, the fill is the candle's open (worse
than the stop). Results are reported in % of entry (net of costs) and in R
(multiples of the initial risk).

```bash
python scripts/backtest_gapdown.py data/NIFTY50.csv data/SENSEX.csv --fine data/NIFTY50_1m.csv data/SENSEX_1m.csv --trades
python scripts/backtest_gapdown.py data/NIFTY50.csv --entry open
python scripts/backtest_gapdown.py data/NIFTY50.csv --retrace 0.75 --deadline 12:00
```

Backtests aren't a guarantee of live results.

## Status: rules frozen (27 Nov 2026, re-frozen 28 Nov with the 09:18-close entry, filled gaps skipped)

The values in `gapdown/frozen.py` are frozen. The 09:18-close entry replaced
the bounce entry on 28 Nov, before any forward session had been scored, so the
forward test still starts with sessions after 27 Nov 2026. Don't tune the
rules on the data below.

Results before the freeze (both setups, 5-min signals, 1-min fills, costs
included, 28 Sep – 27 Nov 2026):

| Index | Trades | Win rate | Total |
|---|---|---|---|
| Nifty 50 | 20 | 40 % | +1.94 % |
| Sensex | 16 | 31 % | −0.61 % |
| Bank Nifty | 17 | 18 % | −3.82 % |

With the previous bounce entry these were +1.91 %, +1.93 % and −4.58 %.
None of this is evidence of an edge.
### Forward test

`forward/RESULTS.md` tracks the frozen rules (`gapdown/frozen.py`) on
sessions after 27 Nov 2026 only. A weekly scheduled task fetches new Nifty,
Sensex and Bank Nifty candles from Groww, merges them into `forward/data/`
(`scripts/forward_ingest.py`), so history builds up past Groww's ~90-day
window, then runs `scripts/forward_test.py` and commits the update. The 09:18
entry needs 1-minute candles for every forward session.
