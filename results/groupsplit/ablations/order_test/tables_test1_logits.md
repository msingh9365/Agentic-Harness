| model | variant | share of reports whose order changed | mean abs logit change / SD of clean logits (malware / benign) | mean abs change by stratum of m (malware / benign): m<2 | 2<=m<10 | m>=10 |
|---|---|---|---|---|---|---|
| M3 ATT+bal | (a) window shuffle | 98.7% | 0.213 / 0.393 | 0.000 / 0.000 (n=170) | 1.113 / 1.553 (n=2098) | 2.151 / 2.519 (n=15134) |
| M3 ATT+bal | (b) local shuffle (5) | 98.7% | 0.093 / 0.180 | 0.000 / 0.000 (n=170) | 0.820 / 1.327 (n=2098) | 0.898 / 1.045 (n=15134) |
| M3 ATT+bal | (c) reversal | 99.0% | 0.216 / 0.568 | 0.000 / 0.000 (n=170) | 1.418 / 1.900 (n=2098) | 2.155 / 3.673 (n=15134) |
| M3 ATT+bal | (d) full shuffle (reference) | 98.7% | 0.381 / 1.090 | 0.000 / 0.000 (n=170) | 1.149 / 1.565 (n=2098) | 3.958 / 7.405 (n=15134) |
| Mean-bal (ablation) | (a) window shuffle | 98.7% | 0.310 / 0.356 | 0.000 / 0.000 (n=170) | 1.649 / 1.058 (n=2098) | 2.841 / 1.200 (n=15134) |
| Mean-bal (ablation) | (b) local shuffle (5) | 98.7% | 0.133 / 0.181 | 0.000 / 0.000 (n=170) | 1.284 / 0.848 (n=2098) | 1.149 / 0.551 (n=15134) |
| Mean-bal (ablation) | (c) reversal | 99.0% | 0.236 / 0.532 | 0.000 / 0.000 (n=170) | 2.086 / 1.394 (n=2098) | 2.042 / 1.830 (n=15134) |
| Mean-bal (ablation) | (d) full shuffle (reference) | 98.7% | 0.434 / 1.266 | 0.000 / 0.000 (n=170) | 1.656 / 1.058 (n=2098) | 4.029 / 4.660 (n=15134) |
