# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 177 trades, win rate 39%, avg -0.248R per trade.

Sessions evaluated: **19** (NIFTY 19, SENSEX 19). Last updated 2026-12-24.

A NIFTY and a SENSEX trade on the same day and side, entered within 15 minutes of each other, count as **one trade** with the average of their R: the two indices move almost together, so it is one bet. The backtest column is counted the same way (263 index trades = 177 trades). Forward: 19 index trades = 12 trades.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 12 | 177 |
| Win rate | 50.0% | 39.0% |
| Avg R per trade | +0.079 | -0.248 |
| 95% range for avg R | -0.528 to +0.686 | |
| Total R | +0.95 | |
| Profit factor | 1.22 | 0.62 |
| Max drawdown | 2.21R | 50.28R |
| Max losing streak | 2 | 8 |

## Verdict so far

Too early: 12 of 100 trades. Don't change parameters or draw conclusions yet.

## By index

Each index's own trades, before pairing.

| Index | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 9 | 44% | +0.23 | +2.04 |
| SENSEX | 10 | 50% | +0.05 | +0.51 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 9 | -1.25 |
| Long | 3 | +2.20 |

Exits: time 4, breakeven 3, target 3, stop 2.

## Last 10 trades

| Entry | Index | Side | Exit | R per index | R |
|---|---|---|---|---|---|
| 2026-12-24 13:30 | NIFTY | S | target | +0.23 | +0.23 |
| 2026-12-23 12:10 | NIFTY + SENSEX | S | stop | -1.27 / -1.29 | -1.28 |
| 2026-12-21 11:30 | NIFTY + SENSEX | S | time | +0.60 / +0.15 | +0.38 |
| 2026-12-17 11:55 | NIFTY + SENSEX | L | breakeven | -0.26 / -0.26 | -0.26 |
| 2026-12-16 11:00 | NIFTY + SENSEX | S | time | +1.89 / +1.75 | +1.82 |
| 2026-12-15 12:20 | SENSEX | L | target | +0.32 | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | breakeven | -0.26 | -0.26 |
| 2026-12-11 11:05 | NIFTY + SENSEX | L | target | +2.13 / +2.15 | +2.14 |
| 2026-12-09 12:15 | NIFTY + SENSEX | S | breakeven | -0.31 / -0.29 | -0.30 |
| 2026-12-08 13:20 | SENSEX | S | time | +0.37 | +0.37 |
