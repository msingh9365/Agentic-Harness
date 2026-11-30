### P2: April reports seen / unseen by each model's OWN training set (stored logits; pAUC@1e-2 and TPR@1e-2 computed within the subset; mean ± std over 10 seeds; 95% CI of the seed mean: stratified | cluster)

| model | training set of the model | April subset | reports / malware / benign / groups | pAUC@1e-2 | 95% CI (stratified \| cluster) | TPR@1e-2 | 95% CI (stratified \| cluster) |
|---|---|---|---|---|---|---|---|
| M3 ATT+bal (fixed tokenizer) | all January (75,298) | seen | 6,329 / 2,914 / 3,415 / 637 | 0.824 ± 0.040 | [0.774, 0.873] | [0.714, 0.901] | 0.916 ± 0.009 | [0.902, 0.927] | [0.840, 0.960] |
| R1 windowed M3 (corrected tokenizer) | all January (75,298) | seen | 6,329 / 2,914 / 3,415 / 637 | 0.859 ± 0.019 | [0.828, 0.890] | [0.779, 0.920] | 0.918 ± 0.011 | [0.904, 0.929] | [0.848, 0.959] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) | all January (75,298) | seen | 6,329 / 2,914 / 3,415 / 637 | 0.861 ± 0.017 | [0.834, 0.888] | [0.780, 0.922] | 0.916 ± 0.014 | [0.902, 0.926] | [0.841, 0.959] |
| M3 ATT+bal (fixed tokenizer) | all January (75,298) | unseen | 11,073 / 6,485 / 4,588 / 1,872 | 0.650 ± 0.019 | [0.622, 0.679] | [0.460, 0.770] | 0.721 ± 0.018 | [0.704, 0.741] | [0.547, 0.843] |
| R1 windowed M3 (corrected tokenizer) | all January (75,298) | unseen | 11,073 / 6,485 / 4,588 / 1,872 | 0.565 ± 0.024 | [0.533, 0.596] | [0.365, 0.719] | 0.649 ± 0.022 | [0.632, 0.664] | [0.462, 0.794] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) | all January (75,298) | unseen | 11,073 / 6,485 / 4,588 / 1,872 | 0.627 ± 0.026 | [0.591, 0.662] | [0.475, 0.739] | 0.708 ± 0.025 | [0.694, 0.723] | [0.555, 0.816] |

### Pairwise differences inside a training-set group (points ×100; pAUC@1e-2 outcome by the cluster interval; TPR@1e-2 descriptive)

| difference | subset | pAUC diff | stratified CI | cluster CI | seeds | outcome | TPR@1e-2 diff | TPR CI (stratified \| cluster) |
|---|---|---|---|---|---|---|---|---|
| R1 windowed M3 (corrected tokenizer) − M3 ATT+bal (fixed tokenizer) | seen | +3.54 | [+1.00, +6.42] | [+0.10, +9.65] | 9 up / 1 down | **RESOLVED better** | +0.18 | [-0.55, +1.06] | [-1.36, +2.41] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) − M3 ATT+bal (fixed tokenizer) | seen | +3.68 | [+0.87, +6.82] | [+0.20, +10.02] | 8 up / 2 down | **RESOLVED better** | -0.04 | [-0.64, +0.64] | [-1.15, +1.61] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) − R1 windowed M3 (corrected tokenizer) | seen | +0.14 | [-1.02, +1.30] | [-1.17, +1.55] | 5 up / 5 down | not resolved | -0.22 | [-0.80, +0.32] | [-1.65, +0.67] |
| R1 windowed M3 (corrected tokenizer) − M3 ATT+bal (fixed tokenizer) | unseen | -8.43 | [-11.91, -4.89] | [-25.04, +6.25] | 0 up / 10 down | not resolved | -7.20 | [-9.20, -5.75] | [-23.57, +8.66] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) − M3 ATT+bal (fixed tokenizer) | unseen | -2.24 | [-5.88, +1.10] | [-10.48, +7.63] | 3 up / 7 down | not resolved | -1.23 | [-3.00, -0.00] | [-10.66, +9.55] |
| R1-improve d (log-mean-exp windowed M3, corrected tokenizer) − R1 windowed M3 (corrected tokenizer) | unseen | +6.19 | [+4.43, +7.66] | [-1.99, +16.71] | 10 up / 0 down | not resolved | +5.97 | [+5.15, +6.92] | [-1.45, +15.27] |
