### Clean April test, 10 seeds each, one evaluation per model (all trained on all 75,298 January reports): per-seed mean ± std

| model | n | TPR@1e-3 | TPR@1e-2 | AUC | F1 | **pAUC@1e-2** | pAUC@1e-3 |
|---|---|---|---|---|---|---|---|
| flatten, none (2x2 cell fn) | 10 | 0.509 ± 0.035 | 0.796 ± 0.030 | 0.9684 ± 0.0068 | 0.913 ± 0.008 | 0.674 ± 0.035 | 0.394 ± 0.049 |
| attention, none (2x2 cell an) | 10 | 0.495 ± 0.077 | 0.749 ± 0.096 | 0.9673 ± 0.0063 | 0.897 ± 0.030 | 0.642 ± 0.078 | 0.340 ± 0.084 |
| flatten, balanced (2x2 cell fb) | 10 | 0.570 ± 0.069 | 0.775 ± 0.021 | 0.9608 ± 0.0112 | 0.897 ± 0.020 | 0.695 ± 0.023 | 0.480 ± 0.067 |
| attention, balanced (2x2 cell ab) | 10 | 0.574 ± 0.072 | 0.781 ± 0.010 | 0.9726 ± 0.0039 | 0.913 ± 0.015 | 0.703 ± 0.018 | 0.457 ± 0.071 |
| final M3 (attention, balanced, 3 epochs) | 10 | 0.567 ± 0.047 | 0.790 ± 0.019 | 0.9693 ± 0.0065 | 0.913 ± 0.011 | 0.705 ± 0.025 | 0.443 ± 0.089 |
| **mean, none (mn)** | 10 | 0.515 ± 0.066 | 0.783 ± 0.021 | 0.9696 ± 0.0059 | 0.906 ± 0.013 | 0.675 ± 0.028 | 0.360 ± 0.069 |
| **mean, balanced (mb)** | 10 | 0.570 ± 0.059 | 0.786 ± 0.008 | 0.9724 ± 0.0057 | 0.912 ± 0.014 | 0.704 ± 0.018 | 0.422 ± 0.074 |
| **M3-natural (nat)** | 10 | 0.538 ± 0.039 | 0.794 ± 0.017 | 0.9696 ± 0.0056 | 0.912 ± 0.010 | 0.698 ± 0.018 | 0.413 ± 0.061 |


(F1 at logit 0. TPR@1e-2 = detection at the clean 1% threshold, set on the April benign scores of each model and seed. The 2x2 cells and the final M3 are the stored models; their settings differ: 2x2 cells 1 epoch, final M3 3 epochs, all lr 1e-3.)

10-seed ensembles (mean logit):

| model | TPR@1e-3 | TPR@1e-2 | AUC | F1 | **pAUC@1e-2** | pAUC@1e-3 |
|---|---|---|---|---|---|---|
| flatten, none (2x2 cell fn) | 0.596 | 0.847 | 0.9765 | 0.920 | **0.738** | 0.485 |
| attention, none (2x2 cell an) | 0.539 | 0.789 | 0.9741 | 0.915 | **0.685** | 0.392 |
| flatten, balanced (2x2 cell fb) | 0.675 | 0.789 | 0.9657 | 0.899 | **0.733** | 0.571 |
| attention, balanced (2x2 cell ab) | 0.638 | 0.792 | 0.9783 | 0.925 | **0.727** | 0.535 |
| final M3 (attention, balanced, 3 epochs) | 0.597 | 0.800 | 0.9752 | 0.919 | **0.730** | 0.532 |
| **mean, none (mn)** | 0.563 | 0.795 | 0.9737 | 0.916 | **0.710** | 0.436 |
| **mean, balanced (mb)** | 0.612 | 0.795 | 0.9781 | 0.903 | **0.728** | 0.504 |
| **M3-natural (nat)** | 0.640 | 0.829 | 0.9754 | 0.923 | **0.731** | 0.506 |


### Seen / unseen: pAUC@1e-2 on the April reports whose API sequence (hash_apis) is seen (6,329 reports) or not seen (11,073) in all of January (mean ± std over 10 seeds)

| model | seen | unseen |
|---|---|---|
| flatten, none (2x2 cell fn) | 0.817 ± 0.043 | 0.610 ± 0.036 |
| attention, none (2x2 cell an) | 0.748 ± 0.063 | 0.596 ± 0.090 |
| flatten, balanced (2x2 cell fb) | 0.839 ± 0.018 | 0.626 ± 0.029 |
| attention, balanced (2x2 cell ab) | 0.826 ± 0.028 | 0.645 ± 0.014 |
| final M3 (attention, balanced, 3 epochs) | 0.824 ± 0.040 | 0.650 ± 0.019 |
| **mean, none (mn)** | 0.768 ± 0.039 | 0.636 ± 0.044 |
| **mean, balanced (mb)** | 0.816 ± 0.030 | 0.653 ± 0.012 |
| **M3-natural (nat)** | 0.795 ± 0.046 | 0.653 ± 0.017 |


### Detection rate per family, thresholds on the APRIL benign scores (%; clean and windows_syswow64 = false-positive rate, equal to the target BY CONSTRUCTION)

| family | n | fn | an | fb | ab | M3 | mn | mb | nat |
|---|---|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 85.2 ± 1.8 | 79.0 ± 5.5 | 81.0 ± 2.2 | 81.1 ± 0.7 | 81.0 ± 0.9 | 81.3 ± 1.5 | 81.8 ± 0.7 | 81.1 ± 0.9 |
| clean | 7944 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 |
| coinminer | 1684 | 76.5 ± 9.2 | 70.1 ± 10.8 | 71.8 ± 6.7 | 69.0 ± 1.0 | 71.9 ± 6.7 | 72.2 ± 6.8 | 69.4 ± 1.2 | 80.8 ± 8.9 |
| dropper | 252 | 71.3 ± 8.0 | 75.3 ± 6.2 | 79.7 ± 2.5 | 82.1 ± 0.7 | 83.5 ± 1.0 | 77.6 ± 3.8 | 82.1 ± 1.2 | 83.1 ± 1.2 |
| keylogger | 1041 | 84.9 ± 5.1 | 76.6 ± 21.6 | 84.8 ± 6.0 | 86.6 ± 3.1 | 88.7 ± 2.0 | 83.5 ± 3.2 | 87.4 ± 2.9 | 84.7 ± 2.3 |
| ransomware | 2139 | 70.0 ± 4.8 | 69.0 ± 7.2 | 69.5 ± 3.7 | 71.8 ± 3.2 | 72.2 ± 3.1 | 72.8 ± 2.8 | 72.1 ± 3.2 | 68.4 ± 4.0 |
| rat | 1258 | 89.7 ± 2.2 | 81.4 ± 17.4 | 85.8 ± 1.4 | 86.1 ± 1.2 | 86.8 ± 0.9 | 85.8 ± 4.3 | 86.6 ± 1.3 | 86.5 ± 0.8 |
| trojan | 1085 | 78.6 ± 3.3 | 77.7 ± 4.8 | 78.4 ± 1.8 | 80.9 ± 1.3 | 80.8 ± 1.3 | 79.4 ± 3.4 | 81.2 ± 1.1 | 81.7 ± 0.6 |
| windows_syswow64 | 59 | 0.3 ± 0.7 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.5 ± 0.8 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.3 ± 0.7 |


