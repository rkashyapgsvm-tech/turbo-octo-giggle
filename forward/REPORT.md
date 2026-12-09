# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **8** (NIFTY 8, SENSEX 8). Last updated 2026-12-09.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 6 | 263 |
| Win rate | 16.7% | 37.6% |
| Avg R per trade | -0.553 | -0.257 |
| 95% range for avg R | -1.042 to -0.065 | |
| Total R | -3.32 | |
| Profit factor | 0.1 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 6 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 2 | 0% | -0.51 | -1.02 |
| SENSEX | 4 | 25% | -0.58 | -2.31 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 6 | -3.32 |

Exits: time 3, breakeven 2, stop 1.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-09 12:15 | SENSEX | S | 84507.59 | 84507.59 | breakeven | -0.29 |
| 2026-12-09 12:15 | NIFTY | S | 25920.20 | 25920.20 | breakeven | -0.31 |
| 2026-12-08 13:20 | SENSEX | S | 84738.13 | 84584.40 | time | +0.37 |
| 2026-12-03 13:20 | SENSEX | S | 83226.74 | 83381.38 | stop | -1.32 |
| 2026-12-01 12:40 | SENSEX | S | 84513.43 | 84746.87 | time | -1.07 |
| 2026-12-01 12:40 | NIFTY | S | 25946.60 | 25989.70 | time | -0.70 |
