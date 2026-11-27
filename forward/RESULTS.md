# Gap-Down Hold — forward test

Frozen rules (`gapdown/frozen.py`), sessions **after 27 Nov 2026** only. 5-min signals, 1-min fills where available, 0.03 % cost per side. Updated 2026-11-27 18:56.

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

Baseline before the freeze (28 Sep – 27 Nov): Nifty +1.91 % (19 trades), Sensex +1.93 % (14), Bank Nifty −4.58 % (20, out of sample).

Data coverage since the freeze:

| Index | Sessions | Range | Sessions missing 1-min |
|---|---|---|---|
| NIFTY50 | 0 | - → - | 0 |
| SENSEX | 0 | - → - | 0 |
| BANKNIFTY | 0 | - → - | 0 |

Every trade: `forward/trades.csv`.
