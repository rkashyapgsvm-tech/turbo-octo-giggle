# ABCD continuation — trade the second leg of an intraday trend

An ABCD is the shape of a trend that pauses and resumes: an impulse
(**A→B**), a controlled pullback (**B→C**), then a second leg (**C→D**)
that tends to travel about as far as the first. This strategy buys (or
sells) the start of the CD leg and targets D.

```
Bullish                         Bearish
             D                  A
            /                    \        C
      B    /                      \      / \
     / \  /                        \    /   \
    /   \/                          \  /     \
   /     C                           \/       \
  A                                   B        D
```

Defaults are for NSE cash/index intraday on 5-minute candles
(09:15–15:30 IST). Every number is a parameter in `abcd/config.py`.

---

## 1. Finding swings without looking ahead

Points A, B and C are zigzag pivots. A swing high is **confirmed** only once
a candle closes at least `max(1.5 × bar ATR, 0.15 % of price)` below it
(mirror for a swing low). Bar ATR is the rolling 14-bar mean true range of
the 5-minute candles.

This means the strategy learns about C a few bars after C printed, on the
bar that confirms it. That delay is deliberate: a backtest that "sees" the
low the moment it prints is looking ahead and will look far better than any
live result.

## 2. What counts as a valid ABCD

These rules always apply:

| Rule | Default | Why |
|---|---|---|
| Impulse size | AB ≥ **3 × bar ATR** | A small AB is noise, not a trend |
| Pullback depth | BC / AB between **38.2 %** and **78.6 %** | Shallower: no real pullback to buy. Deeper (or through A): the trend has broken |
| Pullback duration | BC bars ≤ **2 ×** AB bars | A pullback that drags on is turning into a range |
| Not already past B | Confirming close still below B (long) | Most of the CD leg would already be gone |
| Time | Signal bar closes between **09:45** and **13:30** | The opening bars are noisy; later setups rarely have time to reach D |

Optional filters, **off by default** (`use_vwap`, `use_volume`, `min_rr`; turn
all three on with `filtered_config()`):

| Filter | When on | Idea |
|---|---|---|
| VWAP | Long only above session VWAP, short only below | Continuation should be with the day's flow |
| Volume | Avg pullback volume ≤ avg impulse volume | Heavy selling into the pullback means distribution, not a pause (skipped for indices with no volume) |
| Reward/risk | Skip if reward to D < **1.5×** risk to the stop | Don't take setups where the entry already ate most of the move |

They are off because in the Aug–Nov 2026 backtest below they removed more
winners than losers. The reward/risk check, when on, uses the actual entry
price, so it is applied after any gap.

## 3. Entry

Two modes (`entry_mode`):

- **`c_confirm`** (default): enter at the open of the bar after C is
  confirmed. Earlier and cheaper, with a tighter stop.
- **`b_break`**: wait for a candle to close beyond B, then enter at the next
  open. Fewer false starts, but a worse price and a smaller distance left to D.
  The setup is cancelled if price closes back through C first.


## 4. Trade management

| Item | Rule |
|---|---|
| Stop | C minus **0.25 × bar ATR** (long). If C breaks, the pattern is gone |
| Target | **D = C + 1.0 × AB** (`cd_ab_ratio`; 1.272 or 1.618 are common extensions) |
| Break-even | Stop moves to entry once price reaches **+1R** |
| Time exit | Flat by **15:15** |
| Max trades | **2** per day, one at a time |
| Position size | `risk_per_trade` (default 1 % of capital) ÷ (entry − stop) |

Same-bar ambiguity: if a candle touches both stop and target, the
backtester assumes the **stop** was hit first.

## 5. Run it

```bash
python scripts/backtest_abcd.py data/RELIANCE_5m.csv --compare
python scripts/backtest_abcd.py data/NIFTY_5m.json --entry b_break --cd-ratio 1.272
```

`--compare` reruns the same pattern with the VWAP, volume and
reward/risk filters on, so you can see what the filters add or cost. The
report also counts how many setups each filter rejected.

```python
from abcd import ABCDConfig, backtest, load_csv, summarize
days, trades, events = backtest(load_csv("data/HDFCBANK_5m.csv"), ABCDConfig())
print(summarize(trades, days))
print(trades[["entry_time", "a", "b", "c", "retrace", "entry", "stop", "target", "reason", "r_multiple"]])
```

## 6. Why these defaults (and why to distrust them)

Backtest on Groww 5-minute data, 31 Aug – 27 Nov 2026 (60 sessions), 0.03 %
cost per side:

| Version | 6 stocks* | NIFTY 50 index |
|---|---|---|
| 14:30 cutoff, filters on (original defaults) | 147 trades, −5.0R, PF 0.94 | 28 trades, −11.9R |
| 13:30 cutoff, filters on | 116 trades, +15.3R, PF 1.26 | 20 trades, −6.2R |
| **13:30 cutoff, filters off (current defaults)** | **265 trades, +40.5R, PF 1.34** | 35 trades, −9.7R |

\*Reliance, HDFC Bank, ICICI Bank, Infosys, TCS, SBI.

On the stocks, the current defaults were positive in both halves of the
period (+15.7R, +24.9R) and on five of six stocks (Reliance flat). But:

- The cutoff and the filter switch were **chosen after looking at these
  results**, on the same 60 sessions. Treat them as hypotheses until they
  hold up on sessions they were not chosen on.
- Prices mostly rose over the period: longs made +32.5R, shorts +8.0R.
- Costs were 47R of the 88R gross profit. Worse fills erase most of the edge.
- It lost on the NIFTY index in every version tried.

## 7. The trade-off

The zigzag threshold sets the scale of the pattern. A smaller
`pivot_atr_mult` finds more, smaller ABCDs and enters sooner after C, but
many of those "pullbacks" are noise. A larger value finds cleaner patterns
but confirms C later, which raises the entry and cuts the reward to D. Tune
it, along with `min_rr`, on your own data, and check the result on a period
you did not tune on.

## 8. Forward test

The parameters above were frozen on 27 Nov 2026 in `forward/config.json`, and
the strategy is run on every session from **30 Nov 2026** on, for Reliance,
HDFC Bank, ICICI Bank, Infosys, TCS and SBI. None of these sessions were used
to choose the parameters. A scheduled task fetches each day's Groww 5-minute
candles after the close and commits them along with the results:

- `forward/REPORT.md`: running results against the in-sample numbers, with a
  verdict that stays "too early" until there are 100 trades
- `forward/ledger.csv`: every forward trade
- `forward/candles/<SYMBOL>.csv`: the raw candles, so any result can be rebuilt

```bash
python scripts/forward_abcd.py status                         # sessions stored so far
python scripts/forward_abcd.py ingest --symbol TCS file.json  # add candles by hand
python scripts/forward_abcd.py run                            # rebuild ledger + report
```

The forward test always uses the frozen parameters, even if the defaults in
`abcd/config.py` change. If the strategy code changes, the report shows a
warning. At about 4–5 trades a day across the six stocks, 100 trades takes
roughly a month.
