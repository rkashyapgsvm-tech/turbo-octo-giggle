# ABCD forward test: NIFTY + SENSEX

Frozen parameters from `forward/config.json`, applied to sessions from **2026-11-30** on. Backtest reference (2025-12-01 to 2026-11-27 (FYERS)): 263 trades, win rate 38%, avg -0.257R per trade.

Sessions evaluated: **17** (NIFTY 17, SENSEX 17). Last updated 2026-12-23.

## Results

| | Forward | Backtest |
|---|---|---|
| Trades | 16 | 263 |
| Win rate | 50.0% | 37.6% |
| Avg R per trade | +0.306 | -0.257 |
| 95% range for avg R | -0.241 to +0.852 | |
| Total R | +4.89 | |
| Profit factor | 2.09 | 0.61 |
| Max drawdown | 3.32R | 73.7R |
| Max losing streak | 3 | 12 |

## Verdict so far

Too early: 16 of 100 trades. Don't change parameters or draw conclusions yet.

## By stock

| Stock | Trades | Win rate | Avg R | Total R |
|---|---|---|---|---|
| NIFTY | 7 | 43% | +0.44 | +3.08 |
| SENSEX | 9 | 56% | +0.20 | +1.80 |

## By side

| Side | Trades | Total R |
|---|---|---|
| Short | 11 | +0.81 |
| Long | 5 | +4.08 |

Exits: time 7, breakeven 5, target 3, stop 1.

## Last 10 trades

| Entry | Stock | Side | Entry px | Exit px | Exit | R |
|---|---|---|---|---|---|---|
| 2026-12-21 11:30 | SENSEX | S | 83234.08 | 83154.86 | time | +0.15 |
| 2026-12-21 11:30 | NIFTY | S | 25590.80 | 25544.10 | time | +0.60 |
| 2026-12-17 11:55 | SENSEX | L | 83421.38 | 83421.38 | breakeven | -0.26 |
| 2026-12-17 11:55 | NIFTY | L | 25600.25 | 25600.25 | breakeven | -0.26 |
| 2026-12-16 11:00 | SENSEX | S | 83921.64 | 83565.06 | time | +1.75 |
| 2026-12-16 11:00 | NIFTY | S | 25773.80 | 25656.35 | time | +1.89 |
| 2026-12-15 12:20 | SENSEX | L | 84468.08 | 84566.62 | target | +0.32 |
| 2026-12-14 10:45 | NIFTY | S | 25894.75 | 25894.75 | breakeven | -0.26 |
| 2026-12-11 11:05 | SENSEX | L | 83744.42 | 84219.25 | target | +2.15 |
| 2026-12-11 11:05 | NIFTY | L | 25688.80 | 25837.55 | target | +2.13 |
