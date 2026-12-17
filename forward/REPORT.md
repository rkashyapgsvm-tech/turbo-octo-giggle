# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **14** (NIFTY 14, SENSEX 14). Last updated 2026-12-17.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 14 | 263 |
| Win rate | 42.9% | 37.6% |
| Avg R per trade | +0.296 | -0.257 |
| 95% range for avg R | -0.330 to +0.921 | |
| Total R | +4.14 | |
| Profit factor | 1.93 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 14 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 6 | 33% | +0.41 | +2.48 |
| SENSEX | 8 | 50% | +0.21 | +1.66 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 9 | +0.06 |
| Long | 5 | +4.08 |

Exits: time 5, breakeven 5, target 3, stop 1.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-17 11:55 | SENSEX | L | 83421.38 | 83421.38 | breakeven | -0.26 |
| 2026-12-17 11:55 | NIFTY | L | 25600.25 | 25600.25 | breakeven | -0.26 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83565.06 | time | +1.75 |
| 2026-12-16 11:00 | NIFTY | S | 25773.80 | 25656.35 | time | +1.89 |
| 2026-12-15 12:20 | SENSEX | L | 84468.08 | 84566.62 | target | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | 25894.75 | 25894.75 | breakeven | -0.26 |
| 2026-12-11 11:05 | SENSEX | L | 83744.42 | 84219.25 | target | +2.15 |
| 2026-12-11 11:05 | NIFTY | L | 25688.80 | 25837.55 | target | +2.13 |
| 2026-12-09 12:15 | SENSEX | S | 84507.59 | 84507.59 | breakeven | -0.29 |
| 2026-12-09 12:15 | NIFTY | S | 25920.20 | 25920.20 | breakeven | -0.31 |
