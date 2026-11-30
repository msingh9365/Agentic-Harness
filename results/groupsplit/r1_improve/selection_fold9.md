### Step 1: selection on January fold 9 (66,580 train / 8,718 validation; seeds 0, 1, 2; NO April)

Reference = R1-b (variant b, lr 1e-3, epoch 2), stored runs of seeds 0, 1, 2 (copied unchanged; not retrained). Eligible = no seed with AUC < 0.6, mean R20 >= R20_ref - 0.02, mean R100 >= R100_ref - 0.02. Reference numbers (3 seeds): pAUC 0.5876, R20 0.659, R100 0.602; for context the 5-seed R1-b of `selection_tables.md`: pAUC 0.5861, R20 0.667, R100 0.619. The 'FA share > 8 windows' column rests on a handful of benign reports (see the count) and is NOT used for any choice.

| configuration | epoch | val pAUC@1e-2 (mean ± SD) | paired diff to R1-b (seeds up/3) | AUC (min) | TPR@1e-2 | val BCE | train loss | R20 | R100 | FA share > 8 windows (n benign) | status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| b_lr5e-4 | 1 | 0.5780 ± 0.0192 | -0.0096 (1/3) | 0.9133 | 0.688 | 0.491 | 0.213 | 0.583 | 0.512 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| b_lr5e-4 | 2 | 0.5487 ± 0.0276 | -0.0389 (0/3) | 0.9312 | 0.692 | 0.593 | 0.074 | 0.610 | 0.542 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| b_lr5e-4 | 3 | 0.5195 ± 0.0287 | -0.0680 (0/3) | 0.8826 | 0.677 | 0.886 | 0.057 | 0.626 | 0.561 | 13.3% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr1e-3 | 1 | 0.4589 ± 0.0307 | -0.1287 (0/3) | 0.8563 | 0.510 | 0.798 | 0.064 | 0.459 | 0.422 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr1e-3 | 2 | 0.4577 ± 0.0312 | -0.1299 (0/3) | 0.8781 | 0.505 | 0.971 | 0.046 | 0.454 | 0.418 | 6.7% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr1e-3 | 3 | 0.4833 ± 0.0124 | -0.1042 (0/3) | 0.8772 | 0.538 | 1.059 | 0.040 | 0.492 | 0.460 | 40.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr5e-4 | 1 | 0.4571 ± 0.0144 | -0.1305 (0/3) | 0.8594 | 0.520 | 0.925 | 0.068 | 0.495 | 0.474 | 53.3% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr5e-4 | 2 | 0.4591 ± 0.0115 | -0.1284 (0/3) | 0.8599 | 0.518 | 1.027 | 0.046 | 0.496 | 0.469 | 60.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| c_lr5e-4 | 3 | 0.4619 ± 0.0111 | -0.1257 (0/3) | 0.8714 | 0.523 | 1.121 | 0.040 | 0.495 | 0.463 | 40.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| d_lr1e-3 | 1 | 0.5881 ± 0.0539 | +0.0005 (2/3) | 0.9553 | 0.762 | 0.356 | 0.156 | 0.625 | 0.575 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| d_lr1e-3 | 2 | 0.6135 ± 0.0501 | +0.0259 (2/3) | 0.9276 | 0.728 | 0.623 | 0.061 | 0.673 | 0.627 | 0.0% (5) | **top 2** |
| d_lr1e-3 | 3 | 0.5488 ± 0.0304 | -0.0388 (1/3) | 0.9174 | 0.653 | 0.669 | 0.047 | 0.563 | 0.495 | 6.7% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| d_lr5e-4 | 1 | 0.6495 ± 0.0686 | +0.0619 (2/3) | 0.9387 | 0.761 | 0.427 | 0.198 | 0.617 | 0.542 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| d_lr5e-4 | 2 | 0.5959 ± 0.0749 | +0.0084 (1/3) | 0.9287 | 0.710 | 0.540 | 0.068 | 0.636 | 0.574 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| d_lr5e-4 | 3 | 0.5300 ± 0.0363 | -0.0575 (0/3) | 0.9430 | 0.648 | 0.567 | 0.053 | 0.621 | 0.556 | 0.0% (5) | R guard (ref R20 0.659, R100 0.602; margin 0.02) |
| **R1-b lr 1e-3, 3 seeds (reference)** | 2 | 0.5876 ± 0.0554 | - | 0.9075 | 0.713 | 0.763 | 0.065 | 0.659 | 0.602 | n/a | reference |

Top 2 eligible cells by mean validation pAUC@1e-2: **d_lr1e-3 epoch 2**

