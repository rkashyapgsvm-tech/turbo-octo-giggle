# Confirmed ORB forward test: NIFTY + SENSEX

Frozen parameters from `forward_orb/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 298 trades, win rate 21%, avg -0.965R per trade.

Sessions evaluated: **17** (NIFTY 17, SENSEX 17). Last updated 2026-12-23.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 19 | 298 |
| Win rate | 31.6% | 21.1% |
| Avg R per trade | -0.327 | -0.965 |
| 95% range for avg R | -0.971 to +0.317 | |
| Total R | -6.21 | |
| Profit factor | 0.59 | 0.24 |
| Max drawdown | 7.75R | 287.5R |
| Max losing streak | 3 | 35 |

## Verdict so far

Too early: 19 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 10 | 20% | -0.64 | -6.41 |
| SENSEX | 9 | 44% | +0.02 | +0.20 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 12 | -0.32 |
| Long | 7 | -5.88 |

Exits: target 6, stop 5, failed_breakout 4, breakeven 4.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-22 09:50 | SENSEX | S | 82777.50 | 82860.62 | stop | -1.60 |
| 2026-12-22 09:50 | NIFTY | S | 25432.35 | 25432.35 | breakeven | -0.54 |
| 2026-12-18 11:10 | NIFTY | L | 25759.00 | 25716.90 | stop | -1.37 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83690.66 | target | +1.56 |
| 2026-12-16 09:45 | NIFTY | S | 25740.20 | 25791.65 | failed_breakout | -0.92 |
| 2026-12-14 11:00 | NIFTY | S | 25892.40 | 25898.55 | stop | -3.53 |
| 2026-12-14 10:50 | SENSEX | S | 84397.68 | 84247.28 | target | +1.33 |
| 2026-12-09 09:50 | SENSEX | L | 84875.67 | 84785.92 | stop | -1.57 |
| 2026-12-09 09:45 | NIFTY | L | 26036.40 | 25979.60 | failed_breakout | -0.99 |
| 2026-12-08 09:40 | NIFTY | L | 25962.55 | 26023.25 | target | +1.49 |
