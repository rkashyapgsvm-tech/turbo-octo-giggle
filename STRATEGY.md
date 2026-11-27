# Confirmed ORB — an Opening Range Breakout that skips fakeouts

A plain ORB buys the first tick above the opening-range high and sells the
first tick below the low. Most losses come from **fakeouts**: price pokes
through the range, finds no follow-through, and snaps back inside. This
strategy only trades a breakout after it shows evidence that it is real,
and it stops trading a day once that day has produced a fakeout.

Defaults below are for NSE cash/index intraday on 5-minute candles
(session 09:15–15:30 IST). Every number is a parameter in `orb/config.py`.

---

## 1. Build the opening range

| Item | Rule |
|---|---|
| Opening range (OR) | High / low of the first **15 minutes** (09:15–09:30, three 5-min bars) |
| OR width | `OR_high − OR_low` |
| Daily ATR | 14-day ATR from daily bars (or rolling from intraday data) |

### Day filter: skip days where the range itself is unreliable

| Filter | Default | Why |
|---|---|---|
| OR too narrow | width < **0.15 × ATR** | Tiny ranges get broken by noise; the "breakout" means nothing |
| OR too wide | width > **0.80 × ATR** | Most of the day's move already happened; little room left, stops too wide |
| Huge gap | open gaps more than **1.0 × ATR** from prior close | Gap days tend to fill, and opening drives often reverse |

## 2. What counts as a real breakout (all must pass)

A breakout is judged only on a **closed** 5-min candle, never on a wick or tick.

1. **Close beyond a buffer.** The candle closes above `OR_high + buffer`
   (long) or below `OR_low − buffer` (short), where
   `buffer = max(0.10 × OR width, 0.05 % of price)`. A close just 1 tick
   outside the range doesn't count.
2. **Strong candle body.** Body ≥ **50 %** of the candle's high–low range,
   and the close sits in the top 30 % of the candle (long) or bottom 30 %
   (short). Long upper wicks on a breakout candle show rejection.
3. **Volume expansion.** Breakout candle volume ≥ **1.5 ×** the average
   volume of the candles so far today after the OR. (Skipped automatically
   for instruments with no volume, such as indices.)
4. **VWAP alignment.** Long only if close > session VWAP; short only if
   close < VWAP.
5. **Not over-extended.** The close is at most **0.5 × OR width** beyond
   the level. A breakout that has already run far leaves a bad entry and a
   wide stop.
6. **Time window.** Breakout candle closes between 09:30 and **11:30**.
   Late-morning breakouts fail far more often.

## 3. Hold confirmation: the candle that actually filters fakeouts

A candle that passes section 2 is a **candidate**, not an entry. The
strategy then waits **1 more candle** (configurable as `hold_bars`):

- If that candle **closes back inside the range** (below `OR_high` for a
  long), the breakout is marked a **fakeout**: no trade.
- If it closes beyond the level, the breakout is **confirmed** and the
  strategy enters at the **open of the next candle**. A wick back to the
  level is fine: that is a retest that held.

## 4. Fakeout lockout

- If a side fakes out, that side is **locked for the rest of the day**.
- If **both** sides fake out, the day is choppy and the strategy stops trading it.
- At most **one trade per day**. If the trade is stopped out, the day ends.

These rules keep the strategy from re-entering the same failed level again
and again, which is where ORB losses usually pile up.

## 5. Trade management

| Item | Rule |
|---|---|
| Entry | Open of the candle after confirmation |
| Stop | The tighter of: the OR midpoint, or the low (long) / high (short) of the breakout candle. Never further than the opposite side of the range |
| Target | **2R** (twice the initial risk) |
| Break-even | Once price reaches **+1R**, move the stop to entry |
| Failure exit | If a candle closes back inside the OR after entry, exit at that close. A breakout that falls back in has turned into a fakeout |
| Time exit | Flat by **15:15** |
| Gap-down hold | If the day opens **≥ 0.25 %** below the prior close, a short ignores the 2R target and the failure exit and is **held till 15:15**. The stop and break-even move still apply. Longs are managed normally unless `gap_down_hold_longs=True`. Set `gap_down_skip_failure_exit=False` to drop only the target and keep the failure exit |
| Position size | `risk_per_trade` (default 1 % of capital) ÷ (entry − stop) |

Same-bar ambiguity: if a candle touches both stop and target, the
backtester assumes the **stop** was hit first (conservative).

## 6. Why each filter targets fakeouts

| Fakeout pattern | Filter that catches it |
|---|---|
| Wick through the level, close inside | Close-beyond-buffer rule (2.1) |
| Close outside but with a long rejection wick | Body / close-location rule (2.2) |
| Low-participation drift through the level | Volume rule (2.3) |
| Breakout against the session's flow | VWAP rule (2.4) |
| One good candle, then straight back in | Hold confirmation (3) |
| Range chopped back and forth | Fakeout lockout (4) |
| Noise-sized or exhausted range | Day filter (1) |

## 7. The trade-off

Every filter removes some real breakouts along with the fakeouts, and the
hold candle gives up part of the move (you enter later and higher). The
strategy accepts fewer trades and a worse entry price in exchange for a
higher win rate and smaller losing streaks. Use `scripts/backtest.py
--compare` to see the plain ORB and the confirmed ORB side by side on your
own data before trusting any parameter.
