# Contrasts (cluster bootstrap over hash_apis groups: cells = group x class, 1,000 resamples, numpy seed 0; seeds paired by index)

Resolved = the cluster 95% interval excludes 0; 'no difference shown' = the whole interval lies within +-5 points; otherwise inconclusive (NOTES.md section 5). No correction for the number of contrasts. Pre-registered: mb - ab, mb - mn, nat - M3. Descriptive: mn - an, mb - fb.

## Clean April (points x100; mean of the 10 per-seed differences)

| difference | metric | mean difference | cluster 95% CI | seeds | outcome |
|---|---|---|---|---|---|
| mb - ab | **pAUC@1e-2** | +0.13 | [-1.45, +1.74] | 5 up / 5 down | no difference shown (interval within +-5) |
| mb - ab | TPR@1e-3 | -0.43 | [-10.00, +5.91] | 5 up / 5 down | inconclusive |
| mb - ab | TPR@1e-2 (detection at the clean 1% threshold) | +0.46 | [-0.37, +1.79] | 7 up / 3 down | no difference shown (interval within +-5) |
| mb - ab | AUC | -0.03 | [-0.22, +0.12] | 5 up / 5 down | no difference shown (interval within +-5) |
| mb - mn | **pAUC@1e-2** | +2.91 | [-0.47, +6.67] | 9 up / 1 down | inconclusive |
| mb - mn | TPR@1e-3 | +5.54 | [-6.10, +17.05] | 7 up / 3 down | inconclusive |
| mb - mn | TPR@1e-2 (detection at the clean 1% threshold) | +0.30 | [-1.57, +3.77] | 6 up / 4 down | no difference shown (interval within +-5) |
| mb - mn | AUC | +0.27 | [-0.45, +1.35] | 6 up / 4 down | no difference shown (interval within +-5) |
| mn - an | **pAUC@1e-2** | +3.31 | [+1.52, +4.89] | 6 up / 4 down | **RESOLVED higher** |
| mn - an | TPR@1e-3 | +1.94 | [-0.89, +6.31] | 6 up / 4 down | inconclusive |
| mn - an | TPR@1e-2 (detection at the clean 1% threshold) | +3.34 | [+0.76, +4.90] | 7 up / 2 down | **RESOLVED higher** |
| mn - an | AUC | +0.23 | [+0.05, +0.51] | 6 up / 4 down | **RESOLVED higher** |
| mb - fb | **pAUC@1e-2** | +0.92 | [-1.76, +4.05] | 6 up / 4 down | no difference shown (interval within +-5) |
| mb - fb | TPR@1e-3 | -0.02 | [-12.60, +9.68] | 5 up / 5 down | inconclusive |
| mb - fb | TPR@1e-2 (detection at the clean 1% threshold) | +1.09 | [-0.80, +2.96] | 7 up / 3 down | no difference shown (interval within +-5) |
| mb - fb | AUC | +1.16 | [+0.40, +2.40] | 8 up / 2 down | **RESOLVED higher** |
| nat - M3 | **pAUC@1e-2** | -0.69 | [-3.24, +1.97] | 4 up / 6 down | no difference shown (interval within +-5) |
| nat - M3 | TPR@1e-3 | -2.88 | [-7.98, +3.04] | 3 up / 7 down | inconclusive |
| nat - M3 | TPR@1e-2 (detection at the clean 1% threshold) | +0.37 | [-2.58, +3.75] | 5 up / 5 down | no difference shown (interval within +-5) |
| nat - M3 | AUC | +0.03 | [-0.34, +0.40] | 4 up / 6 down | no difference shown (interval within +-5) |


## Under attack, part A (points x100; detection or padded-benign FPR at the clean 1% threshold; bold = the cluster interval excludes 0)

**detection**

| difference | random_20_prepend | random_50_prepend | random_100_prepend | random_200_insert | lgbm_50_prepend |
|---|---|---|---|---|---|
| mb - ab | -2.1 [-5.1, +0.2] | **-12.0 [-16.4, -5.9]** | **-4.6 [-8.5, -1.8]** | **-5.0 [-7.9, -1.9]** | **-33.7 [-42.1, -21.2]** |
| mb - mn | **+17.9 [+11.5, +27.7]** | **+41.1 [+32.0, +49.9]** | **+1.7 [+0.6, +3.4]** | **+26.1 [+17.3, +36.6]** | **+10.7 [+4.3, +22.2]** |
| mn - an | **+7.9 [+5.3, +10.9]** | +0.0 [-1.5, +2.9] | **-0.2 [-0.4, -0.0]** | **+1.9 [+0.8, +3.5]** | **-0.4 [-1.7, -0.0]** |
| mb - fb | **+3.2 [+0.7, +5.7]** | +2.9 [-0.9, +7.0] | **-1.9 [-3.5, -1.0]** | +2.2 [-2.2, +6.5] | **+7.9 [+2.4, +18.1]** |

**padded-benign FPR**

| difference | random_20_prepend | random_50_prepend | random_100_prepend | random_200_insert | lgbm_50_prepend |
|---|---|---|---|---|---|
| mb - ab | -0.1 [-0.2, +0.2] | **-0.3 [-0.4, -0.1]** | **-0.2 [-0.4, -0.1]** | **-0.2 [-0.3, -0.1]** | **-0.1 [-0.2, -0.1]** |
| mb - mn | **+0.7 [+0.5, +1.0]** | **+0.4 [+0.3, +0.9]** | **+0.1 [+0.0, +0.2]** | **+0.2 [+0.1, +0.4]** | +0.0 [+0.0, +0.0] |
| mn - an | +0.0 [-0.0, +0.1] | -0.0 [-0.1, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [-0.0, +0.0] | +0.0 [+0.0, +0.0] |
| mb - fb | **-0.3 [-0.7, -0.1]** | **-0.9 [-1.5, -0.6]** | **-0.8 [-1.6, -0.5]** | **-0.4 [-0.8, -0.3]** | +0.0 [-0.0, +0.0] |



Seeds going each way, detection, mb - ab: random_20_prepend: 1 up / 9 down; random_50_prepend: 0 up / 10 down; random_100_prepend: 0 up / 10 down; random_200_insert: 0 up / 10 down; lgbm_50_prepend: 0 up / 10 down

Seeds going each way, detection, mb - mn: random_20_prepend: 10 up / 0 down; random_50_prepend: 10 up / 0 down; random_100_prepend: 10 up / 0 down; random_200_insert: 10 up / 0 down; lgbm_50_prepend: 10 up / 0 down

Seeds going each way, detection, mn - an: random_20_prepend: 6 up / 4 down; random_50_prepend: 6 up / 4 down; random_100_prepend: 5 up / 4 down; random_200_insert: 5 up / 5 down; lgbm_50_prepend: 0 up / 3 down

Seeds going each way, detection, mb - fb: random_20_prepend: 9 up / 1 down; random_50_prepend: 6 up / 4 down; random_100_prepend: 1 up / 9 down; random_200_insert: 6 up / 4 down; lgbm_50_prepend: 7 up / 3 down

## Under attack, part B (points x100; detection or padded-benign FPR at the clean 1% threshold; bold = the cluster interval excludes 0)

**detection**

| difference | random_20_prepend | random_50_prepend | random_100_prepend | random_200_insert | lgbm_50_prepend | natural_20_prepend | natural_50_prepend | natural_20_insert | natural_50_insert |
|---|---|---|---|---|---|---|---|---|---|
| nat - M3 | -0.1 [-1.6, +1.5] | **+4.1 [+1.8, +7.0]** | **+2.9 [+0.9, +6.2]** | +0.1 [-2.8, +3.4] | **+19.0 [+11.6, +25.7]** | -0.5 [-2.2, +1.0] | +1.0 [-1.3, +3.2] | +1.1 [-1.2, +4.2] | **+3.9 [+0.8, +7.5]** |

**padded-benign FPR**

| difference | random_20_prepend | random_50_prepend | random_100_prepend | random_200_insert | lgbm_50_prepend | natural_20_prepend | natural_50_prepend | natural_20_insert | natural_50_insert |
|---|---|---|---|---|---|---|---|---|---|
| nat - M3 | **+0.4 [+0.1, +1.0]** | **+0.7 [+0.2, +1.5]** | +0.0 [-0.1, +0.1] | +0.1 [-0.0, +0.3] | **+0.2 [+0.1, +0.3]** | +0.0 [-0.5, +0.6] | -0.5 [-1.8, +0.3] | **-0.3 [-0.7, -0.1]** | **-0.7 [-1.6, -0.2]** |



Seeds going each way, detection, nat - M3: random_20_prepend: 4 up / 6 down; random_50_prepend: 8 up / 2 down; random_100_prepend: 9 up / 1 down; random_200_insert: 6 up / 4 down; lgbm_50_prepend: 10 up / 0 down; natural_20_prepend: 4 up / 6 down; natural_50_prepend: 7 up / 2 down; natural_20_insert: 8 up / 2 down; natural_50_insert: 9 up / 1 down

