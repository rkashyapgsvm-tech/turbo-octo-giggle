# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **12** (NIFTY 12, SENSEX 12). Last updated 2026-12-15.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 14 | 298 |
| Win rate | 35.7% | 21.1% |
| Avg R per trade | -0.239 | -0.965 |
| 95% range for avg R | -1.036 to +0.559 | |
| Total R | -3.34 | |
| Profit factor | 0.68 | 0.24 |
| Max drawdown | 4.88R | 287.5R |
| Max losing streak | 3 | 35 |

## Verdict so far

Too early: 14 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 7 | 29% | -0.51 | -3.58 |
| SENSEX | 7 | 43% | +0.03 | +0.23 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 8 | +1.17 |
| Long | 6 | -4.52 |

Exits: target 5, failed_breakout 3, breakeven 3, stop 3.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-14 11:00 | NIFTY | S | 25892.40 | 25898.55 | stop | -3.53 |
| 2026-12-14 10:50 | SENSEX | S | 84397.68 | 84247.28 | target | +1.33 |
| 2026-12-09 09:50 | SENSEX | L | 84875.67 | 84785.92 | stop | -1.57 |
| 2026-12-09 09:45 | NIFTY | L | 26036.40 | 25979.60 | failed_breakout | -0.99 |
| 2026-12-08 09:40 | NIFTY | L | 25962.55 | 26023.25 | target | +1.49 |
| 2026-12-04 10:25 | SENSEX | L | 83777.57 | 83650.16 | stop | -1.39 |
| 2026-12-03 09:50 | NIFTY | S | 25656.15 | 25656.15 | breakeven | -0.22 |
| 2026-12-03 09:45 | SENSEX | S | 83740.80 | 83266.10 | target | +1.79 |
| 2026-12-02 10:15 | SENSEX | S | 83444.19 | 83282.13 | target | +1.38 |
| 2026-12-02 10:15 | NIFTY | S | 25603.70 | 25603.70 | breakeven | -0.49 |
