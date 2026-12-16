# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **13** (NIFTY 13, SENSEX 13). Last updated 2026-12-16.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 12 | 263 |
| Win rate | 50.0% | 37.6% |
| Avg R per trade | +0.388 | -0.257 |
| 95% range for avg R | -0.333 to +1.109 | |
| Total R | +4.66 | |
| Profit factor | 2.18 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 12 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 5 | 40% | +0.55 | +2.74 |
| SENSEX | 7 | 57% | +0.27 | +1.92 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 9 | +0.06 |
| Long | 3 | +4.60 |

Exits: time 5, breakeven 3, target 3, stop 1.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83565.06 | time | +1.75 |
| 2026-12-16 11:00 | NIFTY | S | 25773.80 | 25656.35 | time | +1.89 |
| 2026-12-15 12:20 | SENSEX | L | 84468.08 | 84566.62 | target | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | 25894.75 | 25894.75 | breakeven | -0.26 |
| 2026-12-11 11:05 | SENSEX | L | 83744.42 | 84219.25 | target | +2.15 |
| 2026-12-11 11:05 | NIFTY | L | 25688.80 | 25837.55 | target | +2.13 |
| 2026-12-09 12:15 | SENSEX | S | 84507.59 | 84507.59 | breakeven | -0.29 |
| 2026-12-09 12:15 | NIFTY | S | 25920.20 | 25920.20 | breakeven | -0.31 |
| 2026-12-08 13:20 | SENSEX | S | 84738.13 | 84584.40 | time | +0.37 |
| 2026-12-03 13:20 | SENSEX | S | 83226.74 | 83381.38 | stop | -1.32 |
