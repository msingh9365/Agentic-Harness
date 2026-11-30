### Selection on January fold 4 (67,831 train / 7,467 validation; seeds 0, 1, 2; NO April)

Reference R0 (M3 recipe on R0, lr 1e-3, epoch 3, 3 seeds): pAUC 0.6094, R20 0.726, R100 0.098. A cell is eligible if, on BOTH folds, mean R20 and mean R100 are not more than 0.02 below R0's. R0 fold 4 = trained by this job. 

| representation | lr | epoch | val pAUC@1e-2 (mean ± SD) | AUC (min) | TPR@1e-2 | val BCE | train loss | R20 | R100 | status |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 0.0005 | 1 | 0.5542 ± 0.0197 | 0.9535 | 0.755 | 0.419 | 0.208 | 0.688 | 0.001 |  |
| T1 | 0.0005 | 2 | 0.5312 ± 0.0850 | 0.9503 | 0.745 | 0.393 | 0.073 | 0.695 | 0.000 |  |
| T1 | 0.0005 | 3 | 0.5726 ± 0.0295 | 0.9598 | 0.741 | 0.452 | 0.056 | 0.683 | 0.000 |  |
| T1 | 0.001 | 1 | 0.5999 ± 0.0326 | 0.9541 | 0.746 | 0.402 | 0.165 | 0.689 | 0.000 |  |
| T1 | 0.001 | 2 | 0.4941 ± 0.0721 | 0.9479 | 0.696 | 0.347 | 0.064 | 0.670 | 0.001 |  |
| T1 | 0.001 | 3 | 0.5451 ± 0.0347 | 0.9533 | 0.713 | 0.496 | 0.050 | 0.689 | 0.000 |  |
| T2 | 0.0005 | 1 | 0.6042 ± 0.0514 | 0.9496 | 0.791 | 0.461 | 0.206 | 0.722 | 0.120 |  |
| T2 | 0.0005 | 2 | 0.5040 ± 0.0201 | 0.9593 | 0.793 | 0.359 | 0.073 | 0.734 | 0.113 |  |
| T2 | 0.0005 | 3 | 0.6453 ± 0.0194 | 0.9681 | 0.793 | 0.400 | 0.055 | 0.730 | 0.105 |  |
| T2 | 0.001 | 1 | 0.6506 ± 0.0308 | 0.9569 | 0.796 | 0.403 | 0.164 | 0.727 | 0.091 |  |
| T2 | 0.001 | 2 | 0.6089 ± 0.0763 | 0.9596 | 0.785 | 0.335 | 0.063 | 0.731 | 0.099 |  |
| T2 | 0.001 | 3 | 0.6390 ± 0.0294 | 0.9638 | 0.781 | 0.420 | 0.049 | 0.719 | 0.043 |  |

R0 per epoch (lr 1e-3): epoch 1: pAUC 0.6015, R20 0.736, R100 0.084; epoch 2: pAUC 0.5849, R20 0.732, R100 0.107; epoch 3: pAUC 0.6094, R20 0.726, R100 0.098

### Eligibility and choice (both folds)

| representation | lr | epoch | mean pAUC over the two folds | eligible | reason |
|---|---|---|---|---|---|
| T1 | 0.0005 | 1 | 0.5006 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T1 | 0.0005 | 2 | 0.4945 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T1 | 0.0005 | 3 | 0.5135 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T1 | 0.001 | 1 | 0.5211 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T1 | 0.001 | 2 | 0.4843 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T1 | 0.001 | 3 | 0.5024 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.0005 | 1 | 0.5289 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.0005 | 2 | 0.4774 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.0005 | 3 | 0.5476 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.001 | 1 | 0.5482 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.001 | 2 | 0.5401 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |
| T2 | 0.001 | 3 | 0.5463 | False | robustness guard on fold 9 (R0 R20 0.477, R100 0.116; margin 0.02) |

**T1: no eligible cell: no final step for this representation**
**T2: no eligible cell: no final step for this representation**

