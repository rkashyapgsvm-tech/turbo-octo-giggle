# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **12** (NIFTY 12, SENSEX 12). Last updated 2026-12-15.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 10 | 263 |
| Win rate | 40.0% | 37.6% |
| Avg R per trade | +0.102 | -0.257 |
| 95% range for avg R | -0.641 to +0.844 | |
| Total R | +1.02 | |
| Profit factor | 1.26 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 10 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 4 | 25% | +0.21 | +0.86 |
| SENSEX | 6 | 50% | +0.03 | +0.16 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 7 | -3.58 |
| Long | 3 | +4.60 |

Exits: time 3, breakeven 3, target 3, stop 1.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-15 12:20 | SENSEX | L | 84468.08 | 84566.62 | target | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | 25894.75 | 25894.75 | breakeven | -0.26 |
| 2026-12-11 11:05 | SENSEX | L | 83744.42 | 84219.25 | target | +2.15 |
| 2026-12-11 11:05 | NIFTY | L | 25688.80 | 25837.55 | target | +2.13 |
| 2026-12-09 12:15 | SENSEX | S | 84507.59 | 84507.59 | breakeven | -0.29 |
| 2026-12-09 12:15 | NIFTY | S | 25920.20 | 25920.20 | breakeven | -0.31 |
| 2026-12-08 13:20 | SENSEX | S | 84738.13 | 84584.40 | time | +0.37 |
| 2026-12-03 13:20 | SENSEX | S | 83226.74 | 83381.38 | stop | -1.32 |
| 2026-12-01 12:40 | SENSEX | S | 84513.43 | 84746.87 | time | -1.07 |
| 2026-12-01 12:40 | NIFTY | S | 25946.60 | 25989.70 | time | -0.70 |
