# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **13** (NIFTY 13, SENSEX 13). Last updated 2026-12-16.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 16 | 298 |
| Win rate | 37.5% | 21.1% |
| Avg R per trade | -0.169 | -0.965 |
| 95% range for avg R | -0.904 to +0.566 | |
| Total R | -2.70 | |
| Profit factor | 0.77 | 0.24 |
| Max drawdown | 5.8R | 287.5R |
| Max losing streak | 3 | 35 |

## Verdict so far

Too early: 16 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 8 | 25% | -0.56 | -4.50 |
| SENSEX | 8 | 50% | +0.22 | +1.80 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 10 | +1.82 |
| Long | 6 | -4.52 |

Exits: target 6, failed_breakout 4, breakeven 3, stop 3.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83690.66 | target | +1.56 |
| 2026-12-16 09:45 | NIFTY | S | 25740.20 | 25791.65 | failed_breakout | -0.92 |
| 2026-12-14 11:00 | NIFTY | S | 25892.40 | 25898.55 | stop | -3.53 |
| 2026-12-14 10:50 | SENSEX | S | 84397.68 | 84247.28 | target | +1.33 |
| 2026-12-09 09:50 | SENSEX | L | 84875.67 | 84785.92 | stop | -1.57 |
| 2026-12-09 09:45 | NIFTY | L | 26036.40 | 25979.60 | failed_breakout | -0.99 |
| 2026-12-08 09:40 | NIFTY | L | 25962.55 | 26023.25 | target | +1.49 |
| 2026-12-04 10:25 | SENSEX | L | 83777.57 | 83650.16 | stop | -1.39 |
| 2026-12-03 09:50 | NIFTY | S | 25656.15 | 25656.15 | breakeven | -0.22 |
| 2026-12-03 09:45 | SENSEX | S | 83740.80 | 83266.10 | target | +1.79 |
