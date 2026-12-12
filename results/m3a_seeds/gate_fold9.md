# Job I gate, January fold 9 (validation only, seeds 3-12, epoch 3; no April number)

**Gate on this fold: FAIL** (R20 0.435 < ref 0.473 - 0.02)

Mean over 10 seeds (SD in brackets). Detection = share of validation malware above the clean 1 % threshold of the same model and seed; FPR = share of validation benign above it after the same edit.

| model | pauc | R20 | R100 | A200 | A1000 | IL | fpr_A1000 | AUC min |
|---|---|---|---|---|---|---|---|---|
| M3 (ref) | 0.464 (0.014) | 0.473 (0.025) | 0.072 (0.023) | 0.242 (0.021) | 0.242 (0.021) | 0.242 (0.021) | 0.004 (0.001) | 0.929 |
| M3-A | 0.461 (0.015) | 0.435 (0.029) | 0.123 (0.024) | 0.282 (0.046) | 0.282 (0.046) | 0.282 (0.046) | 0.004 (0.001) | 0.925 |
| limit for M3-A | 0.444 | 0.453 | 0.052 | | | | 0.020 | 0.600 |

## Paired difference M3-A minus M3 (same seed), points, mean [95 % t interval], seeds above / below (context only)

| metric | mean | 95 % interval | above / below |
|---|---|---|---|
| pauc | -0.3 | [-1.4, +0.8] | 5 / 5 |
| R20 | -3.8 | [-6.2, -1.3] | 2 / 8 |
| R100 | +5.2 | [+3.1, +7.2] | 10 / 0 |
| A200 | +4.0 | [+1.0, +7.1] | 8 / 2 |
| A1000 | +4.0 | [+1.0, +7.1] | 8 / 2 |
| IL | +4.0 | [+0.9, +7.1] | 8 / 2 |
| fpr_A1000 | -0.0 | [-0.2, +0.1] | 5 / 5 |

## Pooled 13 seeds (Job F seeds 0-2 + these 10; context only, decides nothing)

| model | pauc | R20 | R100 | A200 | A1000 | IL | fpr_A1000 |
|---|---|---|---|---|---|---|---|
| M3 (ref) | 0.464 | 0.474 | 0.082 | 0.242 | 0.242 | 0.242 | 0.004 |
| M3-A | 0.468 | 0.440 | 0.128 | 0.303 | 0.303 | 0.302 | 0.004 |
| paired diff (pts) | +0.4 [-0.8, +1.6] | -3.4 [-5.3, -1.5] | +4.6 [+2.6, +6.6] | +6.1 [+2.3, +9.9] | +6.1 [+2.3, +9.9] | +6.0 [+2.3, +9.7] | -0.0 [-0.1, +0.1] |
