# Confirmed ORB

An Opening Range Breakout strategy that **doesn't trade fakeouts**. It waits
for a breakout to prove itself (a strong closed candle beyond a buffer, with
volume and VWAP on its side, then a second candle that holds outside the
range), and it locks out any side of the range that has already faked out
that day.

- Strategy rules and reasoning: [STRATEGY.md](STRATEGY.md)
- Parameters: `orb/config.py`
- Engine: `orb/strategy.py` (one session), `orb/backtest.py` (many sessions)

## Run a backtest

Data: 5-minute candles, exchange-local timestamps (candle start), columns
`timestamp, open, high, low, close, volume`, as CSV or Groww-style JSON.
Use at least ~30 sessions, because the first days are used to warm up the ATR.

```bash
pip install pandas numpy pytest
python scripts/backtest.py data/RELIANCE_5m.csv --compare        # vs. plain ORB
python scripts/backtest.py data/NIFTY_5m.json --hold-bars 2 --target-r 1.5
python -m pytest -q
```

`--compare` runs a plain ORB (first close beyond the range, no filters,
same stop/target/exit rules) on the same data, so you can see what the
fakeout filters add or cost.

## Use in code

```python
from dataclasses import replace
from orb import ORBConfig, backtest, load_csv, summarize

df = load_csv("data/HDFCBANK_5m.csv")
cfg = replace(ORBConfig(), min_volume_mult=1.3, last_entry_time=__import__("datetime").time(11, 0))
days, trades, events = backtest(df, cfg)
print(summarize(trades, days))
print(events[events.event == "fakeout"])   # breakouts that were skipped
```

Backtests here assume fills at candle opens/levels, with a flat cost of 0.03 %
per side. They aren't a guarantee of live results. Validate on out-of-sample
data before risking capital.

## Other strategies

- [Gap-Down Hold](GAPDOWN.md): on any gap-down day, short a bounce halfway back up the gap, stop above the previous swing high, hold till 15:15; on a small gap up, short the rejected retest of the broken previous swing low with the stop at the bounce high (`gapdown/`, `scripts/backtest_gapdown.py`). Separate from the ORB.
