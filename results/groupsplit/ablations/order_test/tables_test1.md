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
