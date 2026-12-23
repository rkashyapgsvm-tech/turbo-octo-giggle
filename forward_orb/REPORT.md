# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **18** (NIFTY 18, SENSEX 18). Last updated 2026-12-23.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 21 | 298 |
| Win rate | 28.6% | 21.1% |
| Avg R per trade | -0.396 | -0.965 |
| 95% range for avg R | -0.985 to +0.192 | |
| Total R | -8.32 | |
| Profit factor | 0.51 | 0.24 |
| Max drawdown | 9.86R | 287.5R |
| Max losing streak | 5 | 35 |

## Verdict so far

Too early: 21 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 11 | 18% | -0.68 | -7.50 |
| SENSEX | 10 | 40% | -0.08 | -0.82 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 14 | -2.44 |
| Long | 7 | -5.88 |

Exits: failed_breakout 6, target 6, stop 5, breakeven 4.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-23 10:30 | SENSEX | S | 82380.13 | 82532.71 | failed_breakout | -1.02 |
| 2026-12-23 10:30 | NIFTY | S | 25325.50 | 25372.30 | failed_breakout | -1.10 |
| 2026-12-22 09:50 | SENSEX | S | 82777.50 | 82860.62 | stop | -1.60 |
| 2026-12-22 09:50 | NIFTY | S | 25432.35 | 25432.35 | breakeven | -0.54 |
| 2026-12-18 11:10 | NIFTY | L | 25759.00 | 25716.90 | stop | -1.37 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83690.66 | target | +1.56 |
| 2026-12-16 09:45 | NIFTY | S | 25740.20 | 25791.65 | failed_breakout | -0.92 |
| 2026-12-14 11:00 | NIFTY | S | 25892.40 | 25898.55 | stop | -3.53 |
| 2026-12-14 10:50 | SENSEX | S | 84397.68 | 84247.28 | target | +1.33 |
| 2026-12-09 09:50 | SENSEX | L | 84875.67 | 84785.92 | stop | -1.57 |
