# Job H: unfamiliar-report alarm, tables (April opening 37; 3 seeds; values in %, mean ± SD over seeds; contrasts in points with the 95% cluster interval)

All thresholds are set on the 8,003 April benign reports (as every earlier April table). Alone = logit above its 1% threshold. Combined = logit above its 0.5% threshold OR novelty above its 0.5% threshold.

## M1: detection of the held-out family (main claim C1 = combined N1 minus alone)

| held-out family | April reports | alone @1% | combined N1 | C1: N1 minus alone | seeds | | combined N2 | N2 minus alone | seeds | | combined N0 | N0 minus alone | benign flag rate N1 / N2 / N0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 36.3 ± 2.5 | 32.3 ± 3.2 | -3.9 [-16.2, +0.7] | 1 up / 2 down | not resolved | 32.7 ± 2.0 | -3.5 [-15.4, +1.9] | 1 up / 2 down | not resolved | 33.1 ± 3.3 | -3.2 [-15.8, +3.0] (not resolved) | 0.82 / 0.84 / 1.00 |
| coinminer | 1684 | 16.6 ± 2.7 | 16.0 ± 1.6 | -0.6 [-12.5, +8.2] | 1 up / 2 down | not resolved | 16.6 ± 1.5 | +0.0 [-13.8, +4.3] | 1 up / 2 down | not resolved | 16.1 ± 1.6 | -0.5 [-13.6, +8.4] (not resolved) | 0.99 / 1.00 / 1.00 |
| dropper | 252 | 58.3 ± 11.8 | 61.1 ± 6.1 | +2.8 [-3.2, +6.8] | 2 up / 1 down | not resolved | 57.3 ± 6.1 | -1.1 [-9.4, +4.1] | 1 up / 2 down | not resolved | 54.5 ± 4.8 | -3.8 [-12.1, +1.6] (not resolved) | 1.00 / 0.95 / 1.00 |
| keylogger | 1041 | 7.0 ± 1.6 | 7.4 ± 1.3 | +0.4 [-1.5, +1.7] | 1 up / 2 down | not resolved | 9.5 ± 4.0 | +2.6 [-1.3, +3.8] | 2 up / 1 down | not resolved | 10.9 ± 5.9 | +3.9 [-1.9, +5.8] (not resolved) | 0.98 / 0.99 / 0.99 |
| ransomware | 2139 | 17.6 ± 6.0 | 17.3 ± 8.3 | -0.3 [-7.8, +7.2] | 2 up / 1 down | not resolved | 15.7 ± 7.2 | -1.9 [-8.7, +4.8] | 1 up / 2 down | not resolved | 16.2 ± 5.4 | -1.3 [-9.3, +5.2] (not resolved) | 0.97 / 0.97 / 1.00 |
| rat | 1258 | 58.0 ± 5.3 | 63.8 ± 3.3 | +5.8 [-15.5, +21.9] | 3 up / 0 down | not resolved | 45.2 ± 19.5 | -12.8 [-26.4, +12.1] | 1 up / 2 down | not resolved | 41.6 ± 18.7 | -16.4 [-28.8, +4.1] (not resolved) | 0.99 / 0.99 / 0.99 |
| trojan | 1085 | 33.5 ± 9.9 | 42.9 ± 12.9 | +9.3 [-5.1, +17.6] | 3 up / 0 down | not resolved | 45.1 ± 12.2 | +11.6 [-5.3, +21.0] | 3 up / 0 down | not resolved | 40.7 ± 17.3 | +7.1 [-8.8, +15.8] (not resolved) | 0.92 / 0.97 / 0.98 |
| **mean of 7** | | 32.5 | 34.4 | **+1.9 [-3.3, +5.0]** | 2 up / 1 down | not resolved | 31.7 | -0.7 [-5.9, +3.7] | 1 up / 2 down | not resolved | 30.4 | -2.0 [-7.3, +2.0] (not resolved) | |

## M1: separation of the held-out family from April benign by the novelty score

| held-out family | AUC N0 | AUC N1 | AUC N2 | N1 minus N0 (AUC points) | | N2 minus N0 | | pAUC@1e-2 N0 / N1 / N2 (logit) | novelty flag rate @1% N0 / N1 / N2 |
|---|---|---|---|---|---|---|---|---|---|
| backdoor | 0.657 | 0.756 | 0.739 | +9.9 [-3.1, +22.8] 2 up / 1 down | not resolved | +8.2 [-1.3, +18.8] 3 up / 0 down | not resolved | 0.026 / 0.014 / 0.023 (0.268) | 5.8 / 2.3 / 4.8 |
| coinminer | 0.772 | 0.770 | 0.709 | -0.1 [-11.9, +16.9] 1 up / 2 down | not resolved | -6.2 [-12.2, +1.5] 0 up / 3 down | not resolved | 0.034 / 0.031 / 0.019 (0.137) | 10.3 / 10.1 / 4.2 |
| dropper | 0.552 | 0.662 | 0.690 | +11.0 [+1.8, +19.6] 3 up / 0 down | **resolved +** | +13.7 [+6.1, +22.6] 3 up / 0 down | **resolved +** | 0.029 / 0.099 / 0.072 (0.477) | 4.1 / 16.1 / 11.8 |
| keylogger | 0.783 | 0.682 | 0.625 | -10.1 [-21.5, +3.8] 0 up / 3 down | not resolved | -15.8 [-27.7, -1.2] 0 up / 3 down | **resolved -** | 0.038 / 0.014 / 0.028 (0.057) | 6.2 / 2.8 / 5.0 |
| ransomware | 0.805 | 0.710 | 0.741 | -9.5 [-24.4, +7.6] 0 up / 3 down | not resolved | -6.4 [-15.1, +2.9] 0 up / 3 down | not resolved | 0.065 / 0.094 / 0.069 (0.090) | 10.7 / 16.9 / 12.1 |
| rat | 0.723 | 0.744 | 0.863 | +2.1 [-31.2, +18.9] 1 up / 2 down | not resolved | +14.0 [-2.2, +23.9] 3 up / 0 down | not resolved | 0.043 / 0.218 / 0.109 (0.351) | 6.9 / 32.1 / 23.8 |
| trojan | 0.815 | 0.832 | 0.743 | +1.7 [-3.7, +6.8] 2 up / 1 down | not resolved | -7.3 [-16.5, +0.4] 0 up / 3 down | not resolved | 0.107 / 0.149 / 0.146 (0.236) | 15.5 / 21.5 / 20.2 |
| **mean of 7** | 0.730 | 0.737 | 0.730 | +0.7 [-6.3, +7.1] 1 up / 2 down | not resolved | +0.0 [-5.0, +5.0] 2 up / 1 down | not resolved | | |

## M1: side effect on the OTHER (seen) families' April malware

| held-out family | alone @1% | combined N1 | N1 minus alone | | combined N2 | N2 minus alone | |
|---|---|---|---|---|---|---|---|
| backdoor | 75.3 ± 2.2 | 72.5 ± 4.5 | -2.7 [-10.3, -0.2] 1 up / 2 down | **resolved -** | 74.4 ± 6.1 | -0.9 [-9.0, +2.3] 1 up / 2 down | not resolved |
| coinminer | 80.2 ± 2.0 | 77.0 ± 1.7 | -3.2 [-5.8, +0.2] 0 up / 3 down | not resolved | 76.3 ± 2.3 | -3.8 [-6.4, -0.5] 0 up / 3 down | **resolved -** |
| dropper | 73.6 ± 6.3 | 72.3 ± 5.4 | -1.3 [-5.8, +3.0] 0 up / 3 down | not resolved | 71.5 ± 6.2 | -2.1 [-7.8, +2.3] 1 up / 2 down | not resolved |
| keylogger | 77.0 ± 6.4 | 74.4 ± 4.2 | -2.6 [-5.9, -0.1] 0 up / 3 down | **resolved -** | 74.9 ± 4.7 | -2.1 [-4.6, -0.1] 0 up / 3 down | **resolved -** |
| ransomware | 82.3 ± 3.3 | 80.8 ± 2.4 | -1.5 [-5.6, +2.7] 1 up / 2 down | not resolved | 80.6 ± 2.8 | -1.6 [-6.2, +3.3] 2 up / 1 down | not resolved |
| rat | 73.9 ± 2.4 | 70.4 ± 4.8 | -3.5 [-8.9, +2.9] 1 up / 2 down | not resolved | 67.4 ± 3.5 | -6.4 [-11.2, -0.3] 0 up / 3 down | **resolved -** |
| trojan | 75.6 ± 1.2 | 76.5 ± 1.8 | +0.9 [-4.4, +3.8] 2 up / 1 down | not resolved | 74.4 ± 1.9 | -1.2 [-6.5, +0.3] 0 up / 3 down | not resolved |
| **mean of 7** | | | -2.0 [-4.5, -0.2] 0 up / 3 down | **resolved -** | | -2.6 [-5.5, -0.8] 0 up / 3 down | **resolved -** |

## M3: detection of the held-out family (main claim C1 = combined N1 minus alone)

| held-out family | April reports | alone @1% | combined N1 | C1: N1 minus alone | seeds | | combined N2 | N2 minus alone | seeds | | combined N0 | N0 minus alone | benign flag rate N1 / N2 / N0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 58.8 ± 5.6 | 39.2 ± 6.4 | -19.6 [-37.9, -5.0] | 0 up / 3 down | **resolved -** | 39.2 ± 6.3 | -19.6 [-37.8, -4.7] | 0 up / 3 down | **resolved -** | 39.4 ± 6.3 | -19.4 [-37.8, -4.7] (**resolved -**) | 1.00 / 1.00 / 1.00 |
| coinminer | 1684 | 14.0 ± 1.3 | 13.2 ± 1.4 | -0.7 [-11.4, +2.9] | 1 up / 2 down | not resolved | 13.3 ± 1.3 | -0.6 [-11.0, +3.1] | 1 up / 2 down | not resolved | 13.3 ± 1.3 | -0.7 [-11.0, +2.6] (not resolved) | 1.00 / 1.00 / 1.00 |
| dropper | 252 | 65.2 ± 2.6 | 64.2 ± 0.9 | -1.1 [-6.1, +0.8] | 1 up / 2 down | not resolved | 64.2 ± 0.9 | -1.1 [-6.1, +0.9] | 1 up / 2 down | not resolved | 64.2 ± 0.9 | -1.1 [-6.0, +0.9] (not resolved) | 1.00 / 1.00 / 1.00 |
| keylogger | 1041 | 10.7 ± 1.5 | 10.8 ± 0.7 | +0.1 [-4.1, +3.7] | 1 up / 2 down | not resolved | 10.5 ± 0.5 | -0.1 [-4.0, +3.0] | 1 up / 2 down | not resolved | 9.9 ± 1.2 | -0.7 [-5.4, +1.2] (not resolved) | 1.00 / 0.97 / 1.00 |
| ransomware | 2139 | 12.6 ± 5.3 | 9.6 ± 1.4 | -3.0 [-12.3, +0.9] | 1 up / 2 down | not resolved | 9.4 ± 1.3 | -3.2 [-12.6, +0.6] | 0 up / 3 down | not resolved | 9.0 ± 1.4 | -3.6 [-12.4, +0.2] (not resolved) | 1.00 / 1.00 / 1.00 |
| rat | 1258 | 75.7 ± 2.1 | 53.7 ± 10.3 | -22.0 [-40.2, -0.8] | 0 up / 3 down | **resolved -** | 53.7 ± 10.5 | -22.1 [-40.2, -1.0] | 0 up / 3 down | **resolved -** | 54.1 ± 10.1 | -21.6 [-40.1, -0.1] (**resolved -**) | 1.00 / 1.00 / 1.00 |
| trojan | 1085 | 47.0 ± 4.2 | 41.1 ± 10.1 | -5.9 [-20.2, -0.4] | 1 up / 2 down | **resolved -** | 41.1 ± 10.4 | -5.9 [-19.9, -0.1] | 1 up / 2 down | **resolved -** | 42.6 ± 10.8 | -4.4 [-18.4, +1.5] (not resolved) | 1.00 / 1.00 / 1.00 |
| **mean of 7** | | 40.6 | 33.1 | **-7.4 [-12.5, -3.2]** | 0 up / 3 down | **resolved -** | 33.0 | -7.5 [-12.5, -3.2] | 0 up / 3 down | **resolved -** | 33.2 | -7.3 [-12.4, -3.0] (**resolved -**) | |

## M3: separation of the held-out family from April benign by the novelty score

| held-out family | AUC N0 | AUC N1 | AUC N2 | N1 minus N0 (AUC points) | | N2 minus N0 | | pAUC@1e-2 N0 / N1 / N2 (logit) | novelty flag rate @1% N0 / N1 / N2 |
|---|---|---|---|---|---|---|---|---|---|
| backdoor | 0.514 | 0.702 | 0.624 | +18.8 [+11.0, +27.1] 3 up / 0 down | **resolved +** | +11.1 [+5.5, +16.7] 3 up / 0 down | **resolved +** | 0.009 / 0.008 / 0.007 (0.350) | 1.8 / 2.1 / 1.4 |
| coinminer | 0.683 | 0.662 | 0.610 | -2.1 [-6.7, +1.9] 0 up / 3 down | not resolved | -7.3 [-13.1, +0.1] 0 up / 3 down | not resolved | 0.018 / 0.017 / 0.015 (0.106) | 5.5 / 5.2 / 3.3 |
| dropper | 0.401 | 0.518 | 0.465 | +11.7 [+5.4, +18.2] 3 up / 0 down | **resolved +** | +6.4 [-0.5, +13.5] 3 up / 0 down | not resolved | 0.016 / 0.013 / 0.015 (0.602) | 2.2 / 2.1 / 3.0 |
| keylogger | 0.628 | 0.678 | 0.628 | +5.0 [+0.1, +8.2] 3 up / 0 down | **resolved +** | -0.0 [-3.6, +8.7] 1 up / 2 down | not resolved | 0.017 / 0.026 / 0.022 (0.071) | 2.9 / 4.2 / 3.3 |
| ransomware | 0.783 | 0.768 | 0.745 | -1.5 [-3.5, +1.0] 1 up / 2 down | not resolved | -3.8 [-7.9, -0.5] 0 up / 3 down | **resolved -** | 0.025 / 0.029 / 0.026 (0.069) | 4.7 / 4.4 / 4.1 |
| rat | 0.557 | 0.502 | 0.569 | -5.5 [-11.7, +2.3] 1 up / 2 down | not resolved | +1.2 [-6.4, +15.1] 2 up / 1 down | not resolved | 0.010 / 0.008 / 0.006 (0.530) | 1.6 / 1.6 / 1.2 |
| trojan | 0.618 | 0.662 | 0.646 | +4.4 [-0.6, +11.6] 3 up / 0 down | not resolved | +2.7 [-1.3, +8.3] 2 up / 1 down | not resolved | 0.029 / 0.019 / 0.021 (0.365) | 5.2 / 5.0 / 4.9 |
| **mean of 7** | 0.598 | 0.642 | 0.612 | +4.4 [+1.4, +7.7] 3 up / 0 down | **resolved +** | +1.5 [-1.4, +5.4] 3 up / 0 down | not resolved | | |

## M3: side effect on the OTHER (seen) families' April malware

| held-out family | alone @1% | combined N1 | N1 minus alone | | combined N2 | N2 minus alone | |
|---|---|---|---|---|---|---|---|
| backdoor | 77.2 ± 1.1 | 72.7 ± 1.2 | -4.5 [-8.0, -0.4] 0 up / 3 down | **resolved -** | 72.7 ± 1.2 | -4.5 [-8.2, -1.6] 0 up / 3 down | **resolved -** |
| coinminer | 79.4 ± 1.0 | 75.5 ± 2.8 | -3.9 [-7.7, -1.6] 0 up / 3 down | **resolved -** | 75.5 ± 2.8 | -3.9 [-7.6, -1.4] 0 up / 3 down | **resolved -** |
| dropper | 79.1 ± 1.6 | 76.3 ± 1.9 | -2.7 [-7.4, -0.7] 0 up / 3 down | **resolved -** | 76.3 ± 1.8 | -2.8 [-7.2, -0.5] 0 up / 3 down | **resolved -** |
| keylogger | 77.0 ± 1.4 | 73.7 ± 2.6 | -3.2 [-8.6, +1.2] 0 up / 3 down | not resolved | 73.7 ± 2.6 | -3.3 [-8.6, +1.5] 0 up / 3 down | not resolved |
| ransomware | 80.8 ± 0.4 | 78.9 ± 0.5 | -1.9 [-6.5, -0.5] 0 up / 3 down | **resolved -** | 78.7 ± 0.5 | -2.0 [-6.6, -0.5] 0 up / 3 down | **resolved -** |
| rat | 78.5 ± 1.4 | 74.9 ± 2.2 | -3.6 [-7.8, -0.5] 0 up / 3 down | **resolved -** | 74.8 ± 2.0 | -3.8 [-7.9, -0.4] 0 up / 3 down | **resolved -** |
| trojan | 78.9 ± 1.3 | 76.8 ± 0.9 | -2.1 [-6.5, -0.9] 0 up / 3 down | **resolved -** | 76.7 ± 0.9 | -2.2 [-6.6, -0.9] 0 up / 3 down | **resolved -** |
| **mean of 7** | | | -3.1 [-6.1, -1.4] 0 up / 3 down | **resolved -** | | -3.2 [-6.1, -1.4] 0 up / 3 down | **resolved -** |

## M3 minus M1 on the gain of the combined alarm (C4)

| held-out family | N1: M3 minus M1 | | N2: M3 minus M1 | |
|---|---|---|---|---|
| backdoor | -15.7 [-31.5, +1.0] 0 up / 3 down | not resolved | -16.0 [-32.3, +0.4] 0 up / 3 down | not resolved |
| coinminer | -0.2 [-13.3, +10.3] 2 up / 1 down | not resolved | -0.6 [-12.6, +11.6] 2 up / 1 down | not resolved |
| dropper | -3.8 [-10.6, +1.8] 1 up / 2 down | not resolved | +0.0 [-7.8, +6.2] 1 up / 2 down | not resolved |
| keylogger | -0.4 [-4.0, +3.5] 1 up / 2 down | not resolved | -2.7 [-4.8, +3.3] 1 up / 2 down | not resolved |
| ransomware | -2.7 [-10.9, +1.2] 1 up / 2 down | not resolved | -1.3 [-9.3, +2.5] 1 up / 2 down | not resolved |
| rat | -27.8 [-54.0, +13.0] 0 up / 3 down | not resolved | -9.2 [-30.4, +15.1] 1 up / 2 down | not resolved |
| trojan | -15.2 [-28.0, -1.9] 0 up / 3 down | **resolved -** | -17.5 [-28.3, -0.3] 0 up / 3 down | **resolved -** |
| **mean of 7** | -9.4 [-14.2, -2.0] 0 up / 3 down | **resolved -** | -6.8 [-11.2, -1.0] 1 up / 2 down | **resolved -** |

## Final models (all of January, seeds 0-2): April-unseen vs April-seen malware (hash_apis in the January set or not)

April malware: unseen 6485, seen 2914; thresholds on all April benign.

| model | malware | alone @1% | combined N1 | N1 minus alone | | combined N2 | N2 minus alone | | AUC N0 / N1 / N2 | benign flag rate N1 / N2 |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | unseen | 76.2 ± 1.3 | 72.9 ± 4.0 | -3.2 [-7.5, +1.1] 0 up / 3 down | not resolved | 73.4 ± 4.1 | -2.8 [-8.4, +1.1] 1 up / 2 down | not resolved | 0.488 / 0.717 / 0.693 | 0.94 / 0.98 |
| M1 | seen | 88.8 ± 2.1 | 86.3 ± 4.4 | -2.4 [-5.6, +1.3] 0 up / 3 down | not resolved | 86.1 ± 3.9 | -2.7 [-6.3, +0.9] 0 up / 3 down | not resolved | 0.362 / 0.542 / 0.635 | 0.94 / 0.98 |
| M3 | unseen | 73.2 ± 1.0 | 69.4 ± 1.5 | -3.7 [-8.5, +0.8] 0 up / 3 down | not resolved | 69.4 ± 1.4 | -3.8 [-8.8, -0.6] 0 up / 3 down | **resolved -** | 0.478 / 0.476 / 0.437 | 1.00 / 1.00 |
| M3 | seen | 89.6 ± 0.2 | 87.9 ± 1.4 | -1.7 [-7.7, -0.4] 0 up / 3 down | **resolved -** | 88.0 ± 1.5 | -1.6 [-7.6, -0.0] 1 up / 2 down | **resolved -** | 0.390 / 0.303 / 0.330 | 1.00 / 1.00 |

Checks: H1 all within 1e-4: True (failed: none); reference logits = stored: True; lowest April AUC of any model 0.914.
