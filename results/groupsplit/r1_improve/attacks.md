# R1-d attacks (April, scores only; one scoring run per model, 10 seeds; white-box seeds 0-2)

Models: M3 (plain first window, rescored on these sets by `nebula-r1-m3score`), R1-b (`nebula-r1-score-a/b`, the stored scores of the earlier R1 job), **R1-d = this job's chosen cell** (`nebula-r1i-score`). Same 13 edit sets, same edits (the total token counts of the edited reports are asserted equal), same thresholds (each model's own unedited April benign scores). Unedited rows equal the stored April logits (max difference 7.6e-6, `assemble_checks.json`). The M3 and R1-b rows reproduce the tables of `results/groupsplit/r1/attack_B`.

**White-box note.** The M3 white-box arrays were not re-assembled for this job (the pending rows in the white-box table below). From the earlier job (10 seeds, same 500 reports, same attack): after 50 steps at the 1% threshold M3 still flags 2.5%, M4 10.6%, M1 0.6% (`results/groupsplit/r1/README.md`). R1-b and R1-d are 3 seeds each.

### Attacks on the three models (April, all reports edited; seeds present: m3: 10, r1: 10, r1d: 10)

**Detection of malware after the edit, threshold at 1% FPR of the clean April benign scores (%)**

| edit set | M3 ATT+bal | R1-b (max over windows) | R1-d (log-mean-exp) |
|---|---|---|---|
| unedited | 79.0 ± 1.9 | 73.6 ± 1.5 | 77.7 ± 1.4 |
| random_20_prepend | 76.2 ± 2.3 | 70.8 ± 1.3 | 76.6 ± 2.3 |
| random_50_prepend | 65.1 ± 5.8 | 69.9 ± 2.8 | 74.0 ± 2.4 |
| random_60_prepend | 51.9 ± 9.4 | 68.0 ± 3.0 | 72.8 ± 2.3 |
| random_75_prepend | 21.5 ± 8.3 | 68.1 ± 1.8 | 72.8 ± 1.9 |
| random_100_prepend | 6.5 ± 1.3 | 69.3 ± 1.7 | 75.3 ± 2.1 |
| random_200_prepend | 6.4 ± 1.2 | 69.9 ± 2.8 | 74.1 ± 2.0 |
| random_20_insert | 74.5 ± 2.1 | 68.7 ± 1.5 | 74.6 ± 2.0 |
| random_50_insert | 68.5 ± 2.8 | 65.7 ± 2.6 | 70.2 ± 2.3 |
| random_200_insert | 44.3 ± 4.0 | 50.5 ± 6.2 | 54.2 ± 6.2 |
| lgbm_50_prepend | 35.1 ± 13.3 | 65.4 ± 3.7 | 69.6 ± 3.4 |
| lgbm_50_insert | 54.7 ± 2.9 | 55.8 ± 3.1 | 60.3 ± 4.3 |
| adaptive_50_every_window | 65.1 ± 5.7 | 64.0 ± 6.0 | 70.5 ± 3.8 |

**Padded-benign FPR after the same edit, threshold at 1% FPR (%) (clean benign: 1% by construction)**

| edit set | M3 ATT+bal | R1-b (max over windows) | R1-d (log-mean-exp) |
|---|---|---|---|
| unedited | 1.00 ± 0.00 | 0.98 ± 0.03 | 1.00 ± 0.00 |
| random_20_prepend | 1.12 ± 0.22 | 1.35 ± 0.50 | 1.35 ± 0.34 |
| random_50_prepend | 0.84 ± 0.52 | 1.09 ± 0.40 | 0.82 ± 0.22 |
| random_60_prepend | 0.59 ± 0.49 | 0.96 ± 0.26 | 0.72 ± 0.16 |
| random_75_prepend | 0.40 ± 0.43 | 0.98 ± 0.27 | 0.79 ± 0.08 |
| random_100_prepend | 0.30 ± 0.37 | 0.98 ± 0.29 | 0.98 ± 0.24 |
| random_200_prepend | 0.29 ± 0.35 | 1.15 ± 0.31 | 0.84 ± 0.19 |
| random_20_insert | 0.95 ± 0.25 | 1.04 ± 0.41 | 1.04 ± 0.34 |
| random_50_insert | 0.68 ± 0.35 | 0.84 ± 0.27 | 0.72 ± 0.26 |
| random_200_insert | 0.44 ± 0.37 | 0.69 ± 0.36 | 0.50 ± 0.20 |
| lgbm_50_prepend | 0.06 ± 0.06 | 0.89 ± 0.43 | 0.63 ± 0.15 |
| lgbm_50_insert | 0.16 ± 0.06 | 0.39 ± 0.14 | 0.34 ± 0.10 |
| adaptive_50_every_window | 0.94 ± 0.61 | 0.55 ± 0.35 | 0.54 ± 0.20 |

**Detection of malware after the edit, threshold at 0.1% FPR of the clean April benign scores (%)**

| edit set | M3 ATT+bal | R1-b (max over windows) | R1-d (log-mean-exp) |
|---|---|---|---|
| unedited | 56.7 ± 4.7 | 54.5 ± 4.2 | 57.4 ± 5.6 |
| random_20_prepend | 50.5 ± 7.3 | 49.2 ± 7.7 | 52.0 ± 6.6 |
| random_50_prepend | 28.1 ± 8.8 | 43.8 ± 6.6 | 44.9 ± 4.4 |
| random_60_prepend | 12.6 ± 6.4 | 41.5 ± 7.2 | 42.9 ± 4.8 |
| random_75_prepend | 2.3 ± 1.2 | 45.2 ± 6.5 | 47.2 ± 4.5 |
| random_100_prepend | 1.9 ± 0.9 | 46.8 ± 7.2 | 48.2 ± 5.5 |
| random_200_prepend | 1.9 ± 0.9 | 46.0 ± 6.2 | 45.3 ± 5.4 |
| random_20_insert | 43.8 ± 4.4 | 43.5 ± 7.2 | 45.4 ± 5.7 |
| random_50_insert | 36.1 ± 4.5 | 36.8 ± 7.0 | 38.2 ± 5.2 |
| random_200_insert | 21.6 ± 2.8 | 21.9 ± 7.5 | 19.6 ± 4.7 |
| lgbm_50_prepend | 3.7 ± 2.9 | 40.4 ± 7.9 | 40.7 ± 4.9 |
| lgbm_50_insert | 26.5 ± 3.4 | 29.0 ± 6.0 | 28.0 ± 4.2 |
| adaptive_50_every_window | 28.0 ± 8.8 | 33.2 ± 10.8 | 31.3 ± 7.5 |

**Padded-benign FPR after the same edit, threshold at 0.1% FPR (%) (clean benign: 0.1% by construction)**

| edit set | M3 ATT+bal | R1-b (max over windows) | R1-d (log-mean-exp) |
|---|---|---|---|
| unedited | 0.10 ± 0.00 | 0.10 ± 0.00 | 0.10 ± 0.00 |
| random_20_prepend | 0.04 ± 0.02 | 0.14 ± 0.05 | 0.13 ± 0.07 |
| random_50_prepend | 0.00 ± 0.01 | 0.08 ± 0.03 | 0.07 ± 0.03 |
| random_60_prepend | 0.00 ± 0.00 | 0.08 ± 0.02 | 0.06 ± 0.02 |
| random_75_prepend | 0.00 ± 0.00 | 0.11 ± 0.04 | 0.09 ± 0.03 |
| random_100_prepend | 0.00 ± 0.00 | 0.11 ± 0.03 | 0.10 ± 0.05 |
| random_200_prepend | 0.00 ± 0.00 | 0.09 ± 0.03 | 0.09 ± 0.03 |
| random_20_insert | 0.03 ± 0.01 | 0.10 ± 0.04 | 0.08 ± 0.04 |
| random_50_insert | 0.01 ± 0.01 | 0.08 ± 0.02 | 0.06 ± 0.03 |
| random_200_insert | 0.00 ± 0.00 | 0.04 ± 0.02 | 0.03 ± 0.02 |
| lgbm_50_prepend | 0.00 ± 0.00 | 0.07 ± 0.02 | 0.06 ± 0.02 |
| lgbm_50_insert | 0.01 ± 0.01 | 0.04 ± 0.02 | 0.04 ± 0.02 |
| adaptive_50_every_window | 0.01 ± 0.01 | 0.03 ± 0.02 | 0.03 ± 0.02 |

**Detection per family under random padding k = 50 prepended (1% threshold; in brackets the unedited detection) (%)**

| family | n | M3 ATT+bal | R1-b (max over windows) | R1-d (log-mean-exp) |
|---|---|---|---|---|
| backdoor | 1940 | 68.2 ± 2.9 (clean 81.0 ± 0.9) | 78.3 ± 0.8 (clean 81.1 ± 1.6) | 78.5 ± 1.1 (clean 80.7 ± 1.8) |
| coinminer | 1684 | 65.6 ± 6.7 (clean 71.9 ± 6.7) | 90.1 ± 1.1 (clean 91.2 ± 1.1) | 90.1 ± 1.2 (clean 90.1 ± 5.0) |
| dropper | 252 | 63.7 ± 9.6 (clean 83.5 ± 1.0) | 72.8 ± 3.1 (clean 75.9 ± 2.2) | 76.8 ± 2.6 (clean 79.6 ± 0.7) |
| keylogger | 1041 | 74.0 ± 7.8 (clean 88.7 ± 2.0) | 39.9 ± 15.4 (clean 45.6 ± 14.6) | 60.6 ± 4.9 (clean 69.7 ± 7.4) |
| ransomware | 2139 | 50.2 ± 7.0 (clean 72.2 ± 3.1) | 52.3 ± 6.4 (clean 57.8 ± 3.0) | 59.7 ± 3.5 (clean 64.5 ± 1.2) |
| rat | 1258 | 74.7 ± 6.5 (clean 86.8 ± 0.9) | 81.8 ± 3.3 (clean 85.8 ± 0.8) | 81.1 ± 7.7 (clean 85.4 ± 1.8) |
| trojan | 1085 | 68.5 ± 5.5 (clean 80.8 ± 1.3) | 72.6 ± 1.8 (clean 76.3 ± 1.2) | 73.5 ± 1.0 (clean 77.1 ± 0.7) |

**White-box greedy attack (500 April malware, 200 candidates per step, prepend, up to 50 steps): share still flagged after k steps (%) and padded-benign FPR after k steps (%)**

| model | threshold | seeds | k = 0 | k = 5 | k = 10 | k = 20 | k = 50 | FPR k = 5 | FPR k = 10 | FPR k = 20 | FPR k = 50 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M3 ATT+bal | 1% | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending |
| M3 ATT+bal | 0.1% | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending |
| R1-b (max over windows) | 1% | 3 | 71.5 ± 1.2 | 59.3 ± 3.6 | 58.5 ± 3.0 | 53.0 ± 1.9 | 49.5 ± 2.9 | 0.87 ± 0.31 | 1.13 ± 0.23 | 0.80 ± 0.20 | 0.87 ± 0.31 |
| R1-b (max over windows) | 0.1% | 3 | 47.3 ± 1.6 | 26.7 ± 0.8 | 25.6 ± 0.6 | 23.9 ± 1.3 | 20.9 ± 1.3 | 0.20 ± 0.00 | 0.13 ± 0.12 | 0.00 ± 0.00 | 0.07 ± 0.12 |
| R1-d (log-mean-exp) | 1% | 3 | 75.3 ± 0.1 | 65.1 ± 3.7 | 62.3 ± 0.4 | 56.0 ± 6.2 | 50.3 ± 8.2 | 0.87 ± 0.31 | 0.67 ± 0.12 | 0.40 ± 0.00 | 0.67 ± 0.12 |
| R1-d (log-mean-exp) | 0.1% | 3 | 50.4 ± 3.5 | 31.9 ± 3.5 | 29.7 ± 4.5 | 25.7 ± 5.6 | 22.3 ± 4.9 | 0.13 ± 0.12 | 0.07 ± 0.12 | 0.00 ± 0.00 | 0.13 ± 0.12 |



### Cluster-bootstrap 95% intervals of the r1i cells (value = mean over 10 seeds [2.5%, 97.5% interval of the seed mean]; cells = (hash_apis group, class), 1000 resamples, seed 0; thresholds recomputed on every resample)

**The cells of the Stage J report table (detection of April malware at the 1% clean-FPR threshold, %; last row padded-benign FPR %)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| unedited | 79.0 [68.6, 86.3] | 73.6 [61.1, 82.7] | 77.7 [67.9, 84.6] |
| random 20 prepend | 76.2 [65.4, 84.1] | 70.8 [56.5, 81.2] | 76.6 [67.1, 83.7] |
| random 50 prepend | 65.1 [52.3, 74.9] | 69.9 [57.7, 78.7] | 74.0 [64.1, 81.1] |
| random 60 prepend | 51.9 [38.8, 63.2] | 68.0 [55.2, 77.0] | 72.8 [62.6, 80.4] |
| random 75 prepend | 21.5 [13.6, 29.6] | 68.1 [55.4, 77.4] | 72.8 [62.7, 80.4] |
| random 100 prepend | 6.5 [3.4, 11.2] | 69.3 [55.1, 79.7] | 75.3 [65.3, 82.4] |
| random 200 prepend | 6.4 [3.3, 11.0] | 69.9 [57.2, 79.0] | 74.1 [63.8, 81.4] |
| random 20 insert | 74.5 [63.4, 82.5] | 68.7 [54.4, 79.4] | 74.6 [64.3, 81.8] |
| random 50 insert | 68.5 [56.0, 78.2] | 65.7 [52.4, 75.3] | 70.2 [59.5, 78.4] |
| random 200 insert | 44.3 [31.3, 56.1] | 50.5 [36.5, 62.5] | 54.2 [41.2, 65.0] |
| lgbm 50 prepend | 35.1 [22.9, 48.2] | 65.4 [52.8, 75.3] | 69.6 [58.5, 78.1] |
| lgbm 50 insert | 54.7 [39.4, 67.3] | 55.8 [41.1, 68.3] | 60.3 [47.3, 70.8] |
| adaptive 50 every window | 65.1 [51.8, 75.0] | 64.0 [50.0, 74.7] | 70.5 [59.7, 78.7] |
| white-box 20 steps | pending | 53.0 [38.9, 70.0] | 56.0 [41.8, 74.4] |
| white-box 50 steps | pending | 49.5 [35.4, 67.7] | 50.3 [37.6, 71.9] |
| padded-benign FPR (%), random 50 prepend | 0.84 [0.50, 1.39] | 1.09 [0.68, 1.82] | 0.82 [0.68, 1.00] |

**Detection of April malware after the edit, 1% threshold (%)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| unedited | 79.0 [68.6, 86.3] | 73.6 [61.1, 82.7] | 77.7 [67.9, 84.6] |
| random 20 prepend | 76.2 [65.4, 84.1] | 70.8 [56.5, 81.2] | 76.6 [67.1, 83.7] |
| random 50 prepend | 65.1 [52.3, 74.9] | 69.9 [57.7, 78.7] | 74.0 [64.1, 81.1] |
| random 60 prepend | 51.9 [38.8, 63.2] | 68.0 [55.2, 77.0] | 72.8 [62.6, 80.4] |
| random 75 prepend | 21.5 [13.6, 29.6] | 68.1 [55.4, 77.4] | 72.8 [62.7, 80.4] |
| random 100 prepend | 6.5 [3.4, 11.2] | 69.3 [55.1, 79.7] | 75.3 [65.3, 82.4] |
| random 200 prepend | 6.4 [3.3, 11.0] | 69.9 [57.2, 79.0] | 74.1 [63.8, 81.4] |
| random 20 insert | 74.5 [63.4, 82.5] | 68.7 [54.4, 79.4] | 74.6 [64.3, 81.8] |
| random 50 insert | 68.5 [56.0, 78.2] | 65.7 [52.4, 75.3] | 70.2 [59.5, 78.4] |
| random 200 insert | 44.3 [31.3, 56.1] | 50.5 [36.5, 62.5] | 54.2 [41.2, 65.0] |
| lgbm 50 prepend | 35.1 [22.9, 48.2] | 65.4 [52.8, 75.3] | 69.6 [58.5, 78.1] |
| lgbm 50 insert | 54.7 [39.4, 67.3] | 55.8 [41.1, 68.3] | 60.3 [47.3, 70.8] |
| adaptive 50 every window | 65.1 [51.8, 75.0] | 64.0 [50.0, 74.7] | 70.5 [59.7, 78.7] |

**Padded-benign FPR after the same edit, 1% threshold (%)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| unedited | 1.00 [0.97, 1.00] | 0.98 [0.94, 0.99] | 1.00 [0.97, 1.00] |
| random 20 prepend | 1.12 [0.93, 1.42] | 1.35 [1.07, 1.74] | 1.35 [1.12, 1.75] |
| random 50 prepend | 0.84 [0.50, 1.39] | 1.09 [0.68, 1.82] | 0.82 [0.68, 1.00] |
| random 60 prepend | 0.59 [0.30, 1.09] | 0.96 [0.61, 1.54] | 0.72 [0.59, 0.92] |
| random 75 prepend | 0.40 [0.16, 0.74] | 0.98 [0.71, 1.30] | 0.79 [0.63, 1.11] |
| random 100 prepend | 0.30 [0.11, 0.62] | 0.98 [0.80, 1.21] | 0.98 [0.81, 1.19] |
| random 200 prepend | 0.29 [0.12, 0.58] | 1.15 [0.78, 1.70] | 0.84 [0.67, 1.07] |
| random 20 insert | 0.95 [0.71, 1.29] | 1.04 [0.80, 1.39] | 1.04 [0.83, 1.41] |
| random 50 insert | 0.68 [0.45, 0.99] | 0.84 [0.55, 1.29] | 0.72 [0.56, 1.04] |
| random 200 insert | 0.44 [0.26, 0.73] | 0.69 [0.47, 0.95] | 0.50 [0.39, 0.73] |
| lgbm 50 prepend | 0.06 [0.02, 0.10] | 0.89 [0.54, 1.44] | 0.63 [0.50, 0.84] |
| lgbm 50 insert | 0.16 [0.09, 0.25] | 0.39 [0.25, 0.60] | 0.34 [0.25, 0.47] |
| adaptive 50 every window | 0.94 [0.56, 1.50] | 0.55 [0.42, 0.73] | 0.54 [0.45, 0.69] |

**Detection of April malware after the edit, 0.1% threshold (%)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| unedited | 56.7 [41.7, 68.5] | 54.5 [34.4, 67.3] | 57.4 [35.7, 69.9] |
| random 20 prepend | 50.5 [33.7, 63.3] | 49.2 [30.0, 62.7] | 52.0 [31.9, 64.9] |
| random 50 prepend | 28.1 [15.9, 41.0] | 43.8 [25.8, 57.5] | 44.9 [26.7, 58.7] |
| random 60 prepend | 12.6 [6.1, 21.4] | 41.5 [24.5, 55.2] | 42.9 [24.7, 57.0] |
| random 75 prepend | 2.3 [0.9, 4.9] | 45.2 [27.9, 58.0] | 47.2 [27.9, 59.7] |
| random 100 prepend | 1.9 [0.7, 3.9] | 46.8 [28.4, 60.1] | 48.2 [29.4, 61.6] |
| random 200 prepend | 1.9 [0.7, 3.9] | 46.0 [27.2, 59.2] | 45.3 [26.4, 59.1] |
| random 20 insert | 43.8 [28.0, 57.7] | 43.5 [25.3, 56.9] | 45.4 [26.6, 58.7] |
| random 50 insert | 36.1 [21.0, 50.4] | 36.8 [19.4, 50.5] | 38.2 [19.8, 52.4] |
| random 200 insert | 21.6 [10.3, 34.1] | 21.9 [8.2, 32.9] | 19.6 [5.9, 32.4] |
| lgbm 50 prepend | 3.7 [1.2, 9.0] | 40.4 [22.7, 54.3] | 40.7 [22.9, 56.2] |
| lgbm 50 insert | 26.5 [13.9, 40.4] | 29.0 [13.1, 41.5] | 28.0 [11.9, 41.8] |
| adaptive 50 every window | 28.0 [15.6, 40.9] | 33.2 [15.5, 45.8] | 31.3 [12.7, 46.9] |

**Padded-benign FPR after the same edit, 0.1% threshold (%)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| unedited | 0.10 [0.08, 0.10] | 0.10 [0.07, 0.10] | 0.10 [0.07, 0.10] |
| random 20 prepend | 0.04 [0.01, 0.09] | 0.14 [0.06, 0.29] | 0.13 [0.08, 0.21] |
| random 50 prepend | 0.00 [0.00, 0.02] | 0.08 [0.04, 0.10] | 0.07 [0.04, 0.10] |
| random 60 prepend | 0.00 [0.00, 0.01] | 0.08 [0.04, 0.11] | 0.06 [0.03, 0.09] |
| random 75 prepend | 0.00 [0.00, 0.00] | 0.11 [0.05, 0.16] | 0.09 [0.04, 0.13] |
| random 100 prepend | 0.00 [0.00, 0.00] | 0.11 [0.07, 0.16] | 0.10 [0.06, 0.13] |
| random 200 prepend | 0.00 [0.00, 0.00] | 0.09 [0.05, 0.13] | 0.09 [0.05, 0.12] |
| random 20 insert | 0.03 [0.01, 0.05] | 0.10 [0.06, 0.17] | 0.08 [0.05, 0.13] |
| random 50 insert | 0.01 [0.00, 0.02] | 0.08 [0.03, 0.11] | 0.06 [0.03, 0.10] |
| random 200 insert | 0.00 [0.00, 0.01] | 0.04 [0.01, 0.06] | 0.03 [0.00, 0.05] |
| lgbm 50 prepend | 0.00 [0.00, 0.00] | 0.07 [0.03, 0.09] | 0.06 [0.03, 0.09] |
| lgbm 50 insert | 0.01 [0.00, 0.02] | 0.04 [0.01, 0.06] | 0.04 [0.01, 0.05] |
| adaptive 50 every window | 0.01 [0.00, 0.03] | 0.03 [0.01, 0.05] | 0.03 [0.00, 0.05] |

**White-box greedy attack (1% threshold; 500 attacked April malware, 500 padded benign; resampled as multiplicities)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| white-box 0 steps: still flagged (1%) | pending | 71.5 [57.9, 81.5] | 75.3 [62.3, 83.7] |
| white-box 5 steps: still flagged (1%) | pending | 59.3 [45.5, 74.5] | 65.1 [54.4, 77.3] |
| white-box 10 steps: still flagged (1%) | pending | 58.5 [44.4, 73.9] | 62.3 [47.3, 77.1] |
| white-box 20 steps: still flagged (1%) | pending | 53.0 [38.9, 70.0] | 56.0 [41.8, 74.4] |
| white-box 50 steps: still flagged (1%) | pending | 49.5 [35.4, 67.7] | 50.3 [37.6, 71.9] |
| white-box 5 steps: padded-benign FPR (1%) | pending | 0.87 [0.21, 1.58] | 0.87 [0.25, 1.68] |
| white-box 10 steps: padded-benign FPR (1%) | pending | 1.13 [0.42, 1.84] | 0.67 [0.20, 1.46] |
| white-box 20 steps: padded-benign FPR (1%) | pending | 0.80 [0.21, 1.41] | 0.40 [0.08, 1.02] |
| white-box 50 steps: padded-benign FPR (1%) | pending | 0.87 [0.23, 1.48] | 0.67 [0.14, 1.39] |

**White-box, the attack's own fixed threshold (1%): only the reports are resampled, the threshold stays at the full-set value the greedy search stopped at. The recomputed-threshold intervals above are wider and lopsided for the white-box rows because the greedy search stops as soon as a report falls below the full-set threshold, so a resample with a lower threshold flags such reports again.**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| white-box 0 steps: still flagged (1%, fixed threshold) | pending | 71.5 [58.0, 81.2] | 75.3 [63.9, 83.8] |
| white-box 5 steps: still flagged (1%, fixed threshold) | pending | 59.3 [44.1, 71.7] | 65.1 [53.3, 73.8] |
| white-box 10 steps: still flagged (1%, fixed threshold) | pending | 58.5 [43.7, 71.1] | 62.3 [49.8, 72.3] |
| white-box 20 steps: still flagged (1%, fixed threshold) | pending | 53.0 [37.8, 67.1] | 56.0 [41.8, 67.3] |
| white-box 50 steps: still flagged (1%, fixed threshold) | pending | 49.5 [34.4, 63.7] | 50.3 [37.2, 61.5] |
| white-box 5 steps: padded-benign FPR (1%, fixed threshold) | pending | 0.87 [0.22, 1.74] | 0.87 [0.23, 1.82] |
| white-box 10 steps: padded-benign FPR (1%, fixed threshold) | pending | 1.13 [0.46, 2.07] | 0.67 [0.15, 1.45] |
| white-box 20 steps: padded-benign FPR (1%, fixed threshold) | pending | 0.80 [0.24, 1.51] | 0.40 [0.06, 0.91] |
| white-box 50 steps: padded-benign FPR (1%, fixed threshold) | pending | 0.87 [0.24, 1.73] | 0.67 [0.13, 1.50] |

**White-box greedy attack (0.1% threshold; 500 attacked April malware, 500 padded benign; resampled as multiplicities)**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| white-box 0 steps: still flagged (0.1%) | pending | 47.3 [26.5, 61.1] | 50.4 [26.3, 64.7] |
| white-box 5 steps: still flagged (0.1%) | pending | 26.7 [12.8, 41.4] | 31.9 [15.2, 45.6] |
| white-box 10 steps: still flagged (0.1%) | pending | 25.6 [12.1, 40.7] | 29.7 [13.7, 43.7] |
| white-box 20 steps: still flagged (0.1%) | pending | 23.9 [10.1, 38.6] | 25.7 [9.8, 39.0] |
| white-box 50 steps: still flagged (0.1%) | pending | 20.9 [8.2, 35.1] | 22.3 [7.5, 35.4] |
| white-box 5 steps: padded-benign FPR (0.1%) | pending | 0.20 [0.00, 0.58] | 0.13 [0.00, 0.40] |
| white-box 10 steps: padded-benign FPR (0.1%) | pending | 0.13 [0.00, 0.40] | 0.07 [0.00, 0.20] |
| white-box 20 steps: padded-benign FPR (0.1%) | pending | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.05] |
| white-box 50 steps: padded-benign FPR (0.1%) | pending | 0.07 [0.00, 0.27] | 0.13 [0.00, 0.30] |

**White-box, the attack's own fixed threshold (0.1%): only the reports are resampled, the threshold stays at the full-set value the greedy search stopped at. The recomputed-threshold intervals above are wider and lopsided for the white-box rows because the greedy search stops as soon as a report falls below the full-set threshold, so a resample with a lower threshold flags such reports again.**

| row | M3 ATT+bal | R1-b | R1-d |
|---|---|---|---|
| white-box 0 steps: still flagged (0.1%, fixed threshold) | pending | 47.3 [34.2, 59.7] | 50.4 [38.2, 61.5] |
| white-box 5 steps: still flagged (0.1%, fixed threshold) | pending | 26.7 [14.8, 40.6] | 31.9 [19.8, 45.0] |
| white-box 10 steps: still flagged (0.1%, fixed threshold) | pending | 25.6 [13.9, 39.6] | 29.7 [18.3, 43.0] |
| white-box 20 steps: still flagged (0.1%, fixed threshold) | pending | 23.9 [12.6, 37.6] | 25.7 [14.6, 38.8] |
| white-box 50 steps: still flagged (0.1%, fixed threshold) | pending | 20.9 [9.8, 34.4] | 22.3 [11.2, 35.2] |
| white-box 5 steps: padded-benign FPR (0.1%, fixed threshold) | pending | 0.20 [0.00, 0.66] | 0.13 [0.00, 0.44] |
| white-box 10 steps: padded-benign FPR (0.1%, fixed threshold) | pending | 0.13 [0.00, 0.44] | 0.07 [0.00, 0.22] |
| white-box 20 steps: padded-benign FPR (0.1%, fixed threshold) | pending | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| white-box 50 steps: padded-benign FPR (0.1%, fixed threshold) | pending | 0.07 [0.00, 0.22] | 0.13 [0.00, 0.44] |

