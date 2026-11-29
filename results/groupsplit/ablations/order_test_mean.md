# Order test (Test 1, window shuffle) on mean-bal, 10 seeds, with M3 for comparison

Test 1 of `results/order_tests/order_tests.py` (branch `cpu-order-tests`, commit 4c153dc; vendored in `baseline/abl_order/` with the model key `mb`; the M3 row is that branch's stored result, re-analysed with the same `analyze.py`): April, all 17,402 reports, the first 512 tokens; (a) the calls completely inside the window in random order, (b) random order inside groups of 5, (c) reversed, (d) all calls of the report shuffled (reference only). Same verdict rules as the original (order-sensitive: resolved and >= 5 points; bag-of-calls-like: whole cluster interval within +-2 points; otherwise in between / inconclusive). Checks: the unedited reports rebuilt from the call store reproduce the stored April logits of every mean-bal seed (max difference 7.6e-6, `order_test/checks_mb_test1.json`) and the rebuilt rows equal `x_test` token for token.

**Reading.** Mean pooling does not make the model blind to order: shuffling the calls inside the window costs mean-bal 4.35 pAUC points (cluster interval +1.40 to +7.90, 10 of 10 seeds), almost the same as M3 (4.03; +1.83 to +6.67). The local shuffle (groups of 5) costs 0.72 (not resolved, bag-of-calls-like) against 0.43 for M3. The verdicts are the same for both models. So the order sensitivity that M3 has sits in the encoder (positional encoding and attention between tokens), not in the attention pooling; averaging the encoder outputs keeps it. This test says how much the score depends on the arrangement, not which feature of the arrangement the model uses.

| model | variant | pAUC@1e-2 | drop vs clean (points) | cluster 95% CI (points) | seeds down/up | AUC | TPR@1% (own thr) | mean abs logit change malware / benign | verdict |
|---|---|---|---|---|---|---|---|---|---|
| M3 ATT+bal | clean | 0.705 ± 0.025 |  |  |  | 0.9693 | 0.790 |  |  |
| M3 ATT+bal | (a) window shuffle | 0.664 ± 0.027 | +4.03 (RESOLVED) | [+1.83, +6.67] | 10/0 | 0.9626 | 0.759 | 2.029 / 2.350 | in between / inconclusive |
| M3 ATT+bal | (b) local shuffle (5) | 0.701 ± 0.025 | +0.43 (not resolved) | [-0.09, +0.96] | 9/1 | 0.9680 | 0.786 | 0.884 / 1.071 | bag-of-calls-like |
| M3 ATT+bal | (c) reversal | 0.685 ± 0.015 | +1.96 (not resolved) | [-1.10, +5.57] | 9/1 | 0.9597 | 0.753 | 2.065 / 3.375 | in between / inconclusive |
| M3 ATT+bal | (d) full shuffle (reference) | 0.572 ± 0.021 | +13.33 (RESOLVED) | [+7.21, +19.87] | 10/0 | 0.9227 | 0.679 | 3.641 / 6.485 | reference |
| Mean-bal (ablation) | clean | 0.704 ± 0.018 |  |  |  | 0.9724 | 0.786 |  |  |
| Mean-bal (ablation) | (a) window shuffle | 0.660 ± 0.012 | +4.35 (RESOLVED) | [+1.40, +7.90] | 10/0 | 0.9674 | 0.758 | 2.699 / 1.164 | in between / inconclusive |
| Mean-bal (ablation) | (b) local shuffle (5) | 0.697 ± 0.014 | +0.72 (not resolved) | [-0.08, +1.68] | 7/3 | 0.9714 | 0.781 | 1.156 / 0.585 | bag-of-calls-like |
| Mean-bal (ablation) | (c) reversal | 0.678 ± 0.013 | +2.62 (not resolved) | [-0.36, +6.38] | 10/0 | 0.9649 | 0.753 | 2.034 / 1.744 | in between / inconclusive |
| Mean-bal (ablation) | (d) full shuffle (reference) | 0.570 ± 0.023 | +13.35 (RESOLVED) | [+8.30, +18.83] | 10/0 | 0.9286 | 0.694 | 3.756 / 4.091 | reference |


Logit changes and strata:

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
