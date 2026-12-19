# Gap-Down Hold — forward test

Frozen rules (`gapdown/frozen.py`), sessions **after 27 Nov 2026** only. 5-min signals, 1-min fills where available, 0.03 % cost per side. Updated 2026-12-19 04:50.

| Index | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| NIFTY50 | 11 | 27% | -1.38 % | -0.126 % | 1.60 % |
| SENSEX | 10 | 40% | -0.81 % | -0.081 % | 0.95 % |
| BANKNIFTY | 11 | 27% | -0.99 % | -0.090 % | 1.39 % |
| **All** | 32 | 31% | -3.18 % | -0.099 % | 3.54 % |

By setup:

| Setup | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| gap_down | 16 | 38% | -1.25 % | -0.078 % | 2.03 % |
| gap_up | 16 | 25% | -1.93 % | -0.121 % | 1.93 % |

Baseline before the freeze (28 Sep – 27 Nov, 09:18-close entry, filled gaps skipped): Nifty +1.94 % (20 trades), Sensex −0.61 % (16), Bank Nifty −3.82 % (17).

Data coverage since the freeze:

| Index | Sessions | Range | Sessions missing 1-min |
|---|---|---|---|
| NIFTY50 | 15 | 2026-11-30 → 2026-12-18 | 0 |
| SENSEX | 15 | 2026-11-30 → 2026-12-18 | 0 |
| BANKNIFTY | 15 | 2026-11-30 → 2026-12-18 | 0 |

Every trade: `forward/trades.csv`.
