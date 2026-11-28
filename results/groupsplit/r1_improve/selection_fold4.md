### Step 2: confirmation on January fold 4 (67,831 train / 7,467 validation; seeds 0, 1, 2; NO April)

Reference = R1-b (lr 1e-3, epoch 2) trained on fold 4 with the same code: pAUC 0.5083 ± 0.1212, R20 0.763, R100 0.722. Only the cells chosen in Step 1 count for the decision; the other epochs of the same runs are shown in `epochs_fold4.md` for context.

| configuration | epoch | val pAUC@1e-2 (mean ± SD) | paired diff to R1-b (seeds up/3) | AUC (min) | TPR@1e-2 | val BCE | train loss | R20 | R100 | FA share > 8 windows (n benign) | status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| d_lr1e-3 | 2 | 0.6951 ± 0.0181 | +0.1868 (3/3) | 0.9783 | 0.830 | 0.219 | 0.060 | 0.815 | 0.797 | 100.0% (1) | eligible |
| **R1-b lr 1e-3, 3 seeds (reference)** | 2 | 0.5083 ± 0.1212 | - | 0.9707 | 0.746 | 0.301 | 0.065 | 0.763 | 0.722 | n/a | reference |

| cell | eligible fold 9 | eligible fold 4 | pAUC fold 9 | pAUC fold 4 | mean | gain over R1-b fold 9 | gain over R1-b fold 4 |
|---|---|---|---|---|---|---|---|
| d_lr1e-3 epoch 2 | True | True | 0.6135 | 0.6951 | 0.6543 | +0.0259 | +0.1868 |

**Improvement found: d_lr1e-3 epoch 2** (gain over R1-b +0.0259 on fold 9 and +0.1868 on fold 4, both >= 0.02). Step 3 may run.

