# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **19** (NIFTY 19, SENSEX 19). Last updated 2026-12-24.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 23 | 298 |
| Win rate | 34.8% | 21.1% |
| Avg R per trade | -0.252 | -0.965 |
| 95% range for avg R | -0.823 to +0.320 | |
| Total R | -5.79 | |
| Profit factor | 0.66 | 0.24 |
| Max drawdown | 9.86R | 287.5R |
| Max losing streak | 5 | 35 |

## Verdict so far

Too early: 23 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 12 | 25% | -0.54 | -6.47 |
| SENSEX | 11 | 45% | +0.06 | +0.68 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 16 | +0.10 |
| Long | 7 | -5.88 |

Exits: target 8, failed_breakout 6, stop 5, breakeven 4.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-24 10:05 | SENSEX | S | 82509.66 | 82310.18 | target | +1.50 |
| 2026-12-24 09:55 | NIFTY | S | 25399.65 | 25368.15 | target | +1.03 |
| 2026-12-23 10:30 | SENSEX | S | 82380.13 | 82532.71 | failed_breakout | -1.02 |
| 2026-12-23 10:30 | NIFTY | S | 25325.50 | 25372.30 | failed_breakout | -1.10 |
| 2026-12-22 09:50 | SENSEX | S | 82777.50 | 82860.62 | stop | -1.60 |
| 2026-12-22 09:50 | NIFTY | S | 25432.35 | 25432.35 | breakeven | -0.54 |
| 2026-12-18 11:10 | NIFTY | L | 25759.00 | 25716.90 | stop | -1.37 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83690.66 | target | +1.56 |
| 2026-12-16 09:45 | NIFTY | S | 25740.20 | 25791.65 | failed_breakout | -0.92 |
| 2026-12-14 11:00 | NIFTY | S | 25892.40 | 25898.55 | stop | -3.53 |
