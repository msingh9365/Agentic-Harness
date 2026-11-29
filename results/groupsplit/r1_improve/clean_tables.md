### Clean April test, 10 seeds each, one evaluation per model: per-seed mean ± std (all models trained on all 75,298 January reports)

| model | n | TPR@1e-3 | TPR@1e-2 | AUC | F1 | **pAUC@1e-2** | pAUC@1e-3 |
|---|---|---|---|---|---|---|---|
| M3 ATT+bal (final) | 10 | 0.567 ± 0.047 | 0.790 ± 0.019 | 0.9693 ± 0.0065 | 0.913 ± 0.011 | 0.705 ± 0.025 | 0.443 ± 0.089 |
| R1-b (windowed M3, max over windows) | 10 | 0.545 ± 0.042 | 0.736 ± 0.015 | 0.9290 ± 0.0090 | 0.870 ± 0.010 | 0.660 ± 0.016 | 0.404 ± 0.059 |
| **R1-d (windowed M3, log-mean-exp over windows)** | 10 | 0.574 ± 0.056 | 0.777 ± 0.014 | 0.9487 ± 0.0065 | 0.892 ± 0.010 | 0.702 ± 0.023 | 0.424 ± 0.041 |


(F1 is at logit 0, i.e. P(malware) 0.5. TPR@1e-2 is the detection at the clean 1% threshold, set on the April benign scores of each model and seed, so the 1% clean false-positive rate holds by construction.)

10-seed ensembles (mean logit):

| model | TPR@1e-3 | TPR@1e-2 | AUC | F1 | **pAUC@1e-2** | pAUC@1e-3 |
|---|---|---|---|---|---|---|
| M3 ATT+bal (final) | 0.597 | 0.800 | 0.9752 | 0.919 | **0.730** | 0.532 |
| R1-b (windowed M3, max over windows) | 0.610 | 0.737 | 0.9394 | 0.886 | **0.677** | 0.487 |
| **R1-d (windowed M3, log-mean-exp over windows)** | 0.663 | 0.788 | 0.9602 | 0.899 | **0.729** | 0.468 |


### Differences (points ×100; mean of the 10 per-seed differences; stratified and cluster 95% CI; seeds going each way). **Resolved = the CLUSTER interval of pAUC@1e-2 excludes 0.** The seed pairing is by index only (different training runs).

| difference | metric | mean difference | stratified 95% CI | cluster 95% CI | seeds | outcome |
|---|---|---|---|---|---|---|
| r1d − f3 | **pAUC@1e-2** | -0.24 | [-2.75, +2.30] | [-6.70, +6.10] | 4 up / 6 down | not resolved |
| r1d − f3 | TPR@1e-3 | +0.72 | [-9.73, +9.21] | [-15.33, +12.05] | 5 up / 5 down | cluster CI contains 0 (descriptive) |
| r1d − f3 | TPR@1e-2 | -1.34 | [-2.41, -0.43] | [-8.15, +5.73] | 2 up / 7 down | cluster CI contains 0 (descriptive) |
| r1d − f3 | AUC | -2.06 | [-2.29, -1.86] | [-4.70, +0.22] | 0 up / 10 down | cluster CI contains 0 (descriptive) |
| r1d − r1 | **pAUC@1e-2** | +4.28 | [+3.18, +5.29] | [-1.20, +12.14] | 10 up / 0 down | not resolved |
| r1d − r1 | TPR@1e-3 | +2.93 | [-1.44, +7.76] | [-5.48, +12.89] | 5 up / 5 down | cluster CI contains 0 (descriptive) |
| r1d − r1 | TPR@1e-2 | +4.09 | [+3.39, +4.79] | [-0.71, +10.11] | 10 up / 0 down | cluster CI contains 0 (descriptive) |
| r1d − r1 | AUC | +1.97 | [+1.84, +2.10] | [+0.62, +3.71] | 10 up / 0 down | cluster CI excludes 0 (descriptive) |


### Detection rate per family, thresholds on the APRIL benign scores (%; clean and windows_syswow64 = false-positive rate, equal to the target BY CONSTRUCTION)

| family | n | M3 ATT+bal (final) | R1-b (windowed M3, max over windows) | **R1-d (windowed M3, log-mean-exp over windows)** |
|---|---|---|---|---|
| backdoor | 1940 | 81.0 ± 0.9 | 81.1 ± 1.6 | 80.7 ± 1.8 |
| clean | 7944 | 1.0 ± 0.0 | 1.0 ± 0.0 | 1.0 ± 0.0 |
| coinminer | 1684 | 71.9 ± 6.7 | 91.2 ± 1.1 | 90.1 ± 5.0 |
| dropper | 252 | 83.5 ± 1.0 | 75.9 ± 2.2 | 79.6 ± 0.7 |
| keylogger | 1041 | 88.7 ± 2.0 | 45.6 ± 14.6 | 69.7 ± 7.4 |
| ransomware | 2139 | 72.2 ± 3.1 | 57.8 ± 3.0 | 64.5 ± 1.2 |
| rat | 1258 | 86.8 ± 0.9 | 85.8 ± 0.8 | 85.4 ± 1.8 |
| trojan | 1085 | 80.8 ± 1.3 | 76.3 ± 1.2 | 77.1 ± 0.7 |
| windows_syswow64 | 59 | 0.5 ± 0.8 | 0.0 ± 0.0 | 0.0 ± 0.0 |


### The coinminer cluster (265 April reports with one hash_apis; one input counted 265 times)

| model | seeds flagging the cluster (more than half above the 1% threshold) | TPR of the other coinminer reports (%) |
|---|---|---|
| M3 ATT+bal (final) | 1/10 | 83.4 |
| R1-b (windowed M3, max over windows) | 10/10 | 89.5 |
| **R1-d (windowed M3, log-mean-exp over windows)** | 9/10 | 90.2 |


