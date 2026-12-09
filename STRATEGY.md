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

## 8. NIFTY and SENSEX results, and the forward test

**Backtest (FYERS 5-minute, 1 Dec 2025 – 27 Nov 2026, 244 sessions), 0.03 % cost per side:**

| Index | Version | Trades | Win rate | Avg R | Total R | Before costs |
|---|---|---|---|---|---|---|
| NIFTY | As is | 3 | 33% | −0.86 | −2.6R | +1.0R |
| NIFTY | **Volume filter off** | 148 | 24% | −0.69 | **−101.7R** | +0.5R |
| NIFTY | Plain ORB (no filters) | 243 | 18% | −0.80 | −195.3R | −20.9R |
| SENSEX | As is | 38 | 21% | −1.07 | −40.5R | −4.9R |
| SENSEX | **Volume filter off** | 150 | 18% | −1.24 | **−185.8R** | −32.6R |
| SENSEX | Plain ORB (no filters) | 239 | 17% | −0.87 | −208.2R | −36.1R |

FYERS reports volume for the indices, which switches the volume rule (2.3) on;
it then rejects almost every NIFTY breakout. With it off, the strategy is
roughly break-even before costs on NIFTY and loses on SENSEX. The median stop is
about 0.12 % of the index, so the assumed cost is about 0.5R a trade. R is on
index points; option P&L would differ.

**Forward test.** The volume-filter-off version is frozen in
`forward_orb/config.json` and runs on every NIFTY and SENSEX session from
**30 Nov 2026** on. It uses the same candles as the ABCD forward test
(`forward/candles/`), so one daily fetch feeds both. The day filter's daily ATR
for the first sessions comes from `forward_orb/daily_seed.csv`: daily OHLC for
the 20 sessions before the start.

```bash
python scripts/forward_abcd.py ingest --symbol NIFTY fyers.json  # add candles (shared)
python scripts/forward_orb.py run                                # forward_orb/ledger.csv + REPORT.md
```

The report compares against the backtest above (298 trades, avg −0.965R) and
stays "too early" until there are 100 trades.
