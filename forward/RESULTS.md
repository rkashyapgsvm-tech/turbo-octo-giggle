# Gap-Down Hold — forward test

Frozen rules (`gapdown/frozen.py`), sessions **after 27 Nov 2026** only. 5-min signals, 1-min fills where available, 0.03 % cost per side. Updated 2026-11-28 10:42.

| Index | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| NIFTY50 | 0 | – | – | – | – |
| SENSEX | 0 | – | – | – | – |
| BANKNIFTY | 0 | – | – | – | – |
| **All** | 0 | – | – | – | – |

By setup:

| Setup | Trades | Win rate | Total | Avg/trade | Max drawdown |
|---|---|---|---|---|---|
| gap_down | 0 | – | – | – | – |
| gap_up | 0 | – | – | – | – |

Baseline before the freeze (28 Sep – 27 Nov, 09:18-close entry, filled gaps skipped): Nifty +1.94 % (20 trades), Sensex −0.61 % (16), Bank Nifty −3.82 % (17).

Data coverage since the freeze:

| Index | Sessions | Range | Sessions missing 1-min |
|---|---|---|---|
| NIFTY50 | 0 | - → - | 0 |
| SENSEX | 0 | - → - | 0 |
| BANKNIFTY | 0 | - → - | 0 |

Every trade: `forward/trades.csv`.
