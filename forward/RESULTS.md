# Gap-Down Hold — forward test

Frozen rules (`gapdown/frozen.py`), sessions **after 27 Nov 2026** only. 5-min signals, 1-min fills where available, 0.03 % cost per side. Updated 2026-12-12 04:48.

| Index | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| NIFTY50 | 6 | 17% | -1.30 % | -0.217 % | 1.41 % |
| SENSEX | 5 | 40% | -0.58 % | -0.115 % | 0.72 % |
| BANKNIFTY | 6 | 17% | -1.24 % | -0.207 % | 1.39 % |
| **All** | 17 | 24% | -3.12 % | -0.183 % | 3.23 % |

By setup:

| Setup | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| gap_down | 10 | 30% | -2.13 % | -0.213 % | 2.45 % |
| gap_up | 7 | 14% | -0.99 % | -0.142 % | 1.05 % |

Baseline before the freeze (28 Sep – 27 Nov, 09:18-close entry, filled gaps skipped): Nifty +1.94 % (20 trades), Sensex −0.61 % (16), Bank Nifty −3.82 % (17).

Data coverage since the freeze:

| Index | Sessions | Range | Sessions missing 1-min |
|---|---|---|---|
| NIFTY50 | 10 | 2026-11-30 → 2026-12-11 | 0 |
| SENSEX | 10 | 2026-11-30 → 2026-12-11 | 0 |
| BANKNIFTY | 10 | 2026-11-30 → 2026-12-11 | 0 |

Every trade: `forward/trades.csv`.
