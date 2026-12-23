# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **18** (NIFTY 18, SENSEX 18). Last updated 2026-12-23.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 18 | 263 |
| Win rate | 44.4% | 37.6% |
| Avg R per trade | +0.129 | -0.257 |
| 95% range for avg R | -0.410 to +0.668 | |
| Total R | +2.33 | |
| Profit factor | 1.33 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 18 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 8 | 38% | +0.23 | +1.82 |
| SENSEX | 10 | 50% | +0.05 | +0.51 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 13 | -1.75 |
| Long | 5 | +4.08 |

Exits: time 7, breakeven 5, stop 3, target 3.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-23 12:10 | SENSEX | S | 82504.61 | 82674.16 | stop | -1.29 |
| 2026-12-23 12:10 | NIFTY | S | 25351.00 | 25407.55 | stop | -1.27 |
| 2026-12-21 11:30 | SENSEX | S | 83234.08 | 83154.86 | time | +0.15 |
| 2026-12-21 11:30 | NIFTY | S | 25590.80 | 25544.10 | time | +0.60 |
| 2026-12-17 11:55 | SENSEX | L | 83421.38 | 83421.38 | breakeven | -0.26 |
| 2026-12-17 11:55 | NIFTY | L | 25600.25 | 25600.25 | breakeven | -0.26 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83565.06 | time | +1.75 |
| 2026-12-16 11:00 | NIFTY | S | 25773.80 | 25656.35 | time | +1.89 |
| 2026-12-15 12:20 | SENSEX | L | 84468.08 | 84566.62 | target | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | 25894.75 | 25894.75 | breakeven | -0.26 |
