# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **10** (NIFTY 10, SENSEX 10). Last updated 2026-12-12.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 12 | 298 |
| Win rate | 33.3% | 21.1% |
| Avg R per trade | -0.095 | -0.965 |
| 95% range for avg R | -0.791 to +0.600 | |
| Total R | -1.14 | |
| Profit factor | 0.84 | 0.24 |
| Max drawdown | 2.68R | 287.5R |
| Max losing streak | 3 | 35 |

## Verdict so far

Too early: 12 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 6 | 33% | -0.01 | -0.05 |
| SENSEX | 6 | 33% | -0.18 | -1.09 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 6 | +3.37 |
| Long | 6 | -4.52 |

Exits: target 4, failed_breakout 3, breakeven 3, stop 2.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-09 09:50 | SENSEX | L | 84875.67 | 84785.92 | stop | -1.57 |
| 2026-12-09 09:45 | NIFTY | L | 26036.40 | 25979.60 | failed_breakout | -0.99 |
| 2026-12-08 09:40 | NIFTY | L | 25962.55 | 26023.25 | target | +1.49 |
| 2026-12-04 10:25 | SENSEX | L | 83777.57 | 83650.16 | stop | -1.39 |
| 2026-12-03 09:50 | NIFTY | S | 25656.15 | 25656.15 | breakeven | -0.22 |
| 2026-12-03 09:45 | SENSEX | S | 83740.80 | 83266.10 | target | +1.79 |
| 2026-12-02 10:15 | SENSEX | S | 83444.19 | 83282.13 | target | +1.38 |
| 2026-12-02 10:15 | NIFTY | S | 25603.70 | 25603.70 | breakeven | -0.49 |
| 2026-12-01 10:55 | NIFTY | S | 25911.60 | 25871.10 | target | +1.23 |
| 2026-12-01 10:30 | SENSEX | S | 84444.04 | 84444.04 | breakeven | -0.33 |
