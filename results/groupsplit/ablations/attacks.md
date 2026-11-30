# Attacks (April, every report edited; detection of malware / padded-benign false-alarm rate at each model's own clean 1% threshold; mean ± std over 10 seeds)

The 2x2 cells and the final M3 are RE-SCORED here (NOTES.md deviation 1; re-score = stored scores within 1e-4 on every shared set, `checks_rescore.json`). The four natural-order sets exist only for M3 and M3-natural.

**Detection of malware after the edit (%)**

| edit set | fn | an | fb | ab | M3 | mn | mb | nat |
|---|---|---|---|---|---|---|---|---|
| unedited | 79.6 ± 3.0 | 74.9 ± 9.6 | 77.5 ± 2.1 | 78.1 ± 1.0 | 79.0 ± 1.9 | 78.3 ± 2.1 | 78.6 ± 0.8 | 79.4 ± 1.7 |
| random_20_prepend | 17.9 ± 5.8 | 47.4 ± 17.6 | 70.1 ± 2.9 | 75.4 ± 1.6 | 76.2 ± 2.3 | 55.3 ± 2.5 | 73.3 ± 0.8 | 76.1 ± 1.6 |
| random_50_prepend | 12.9 ± 5.0 | 10.3 ± 11.6 | 48.4 ± 6.4 | 63.4 ± 3.1 | 65.1 ± 5.8 | 10.3 ± 6.6 | 51.4 ± 1.8 | 69.2 ± 3.0 |
| random_100_prepend | 16.2 ± 9.3 | 0.4 ± 0.7 | 3.8 ± 1.8 | 6.4 ± 0.9 | 6.5 ± 1.3 | 0.2 ± 0.4 | 1.9 ± 0.3 | 9.3 ± 1.8 |
| random_200_insert | 21.9 ± 6.7 | 14.5 ± 6.4 | 40.3 ± 4.9 | 47.5 ± 2.2 | 44.3 ± 4.0 | 16.4 ± 1.7 | 42.5 ± 1.8 | 44.5 ± 5.4 |
| lgbm_50_prepend | 6.2 ± 1.6 | 0.7 ± 1.3 | 3.1 ± 3.4 | 44.6 ± 9.5 | 35.1 ± 13.3 | 0.3 ± 0.8 | 11.0 ± 5.6 | 54.2 ± 5.9 |
| natural_20_prepend | - | - | - | - | 77.2 ± 2.1 | - | - | 76.6 ± 1.6 |
| natural_50_prepend | - | - | - | - | 69.4 ± 3.6 | - | - | 70.4 ± 2.2 |
| natural_20_insert | - | - | - | - | 75.3 ± 2.3 | - | - | 76.4 ± 1.6 |
| natural_50_insert | - | - | - | - | 69.3 ± 3.2 | - | - | 73.2 ± 2.0 |


**Padded-benign FPR after the same edit (%)** (clean benign: 1% by construction)

| edit set | fn | an | fb | ab | M3 | mn | mb | nat |
|---|---|---|---|---|---|---|---|---|
| unedited | 1.00 ± 0.00 | 1.00 ± 0.00 | 1.00 ± 0.00 | 1.00 ± 0.01 | 1.00 ± 0.00 | 1.00 ± 0.00 | 1.00 ± 0.00 | 1.00 ± 0.00 |
| random_20_prepend | 3.91 ± 3.65 | 0.35 ± 0.21 | 1.36 ± 0.57 | 1.11 ± 0.18 | 1.12 ± 0.22 | 0.36 ± 0.11 | 1.05 ± 0.13 | 1.57 ± 0.54 |
| random_50_prepend | 5.44 ± 4.37 | 0.05 ± 0.07 | 1.34 ± 0.68 | 0.76 ± 0.20 | 0.84 ± 0.52 | 0.03 ± 0.03 | 0.48 ± 0.11 | 1.51 ± 0.79 |
| random_100_prepend | 9.94 ± 8.96 | 0.00 ± 0.00 | 0.82 ± 0.74 | 0.23 ± 0.16 | 0.30 ± 0.37 | 0.00 ± 0.00 | 0.05 ± 0.03 | 0.32 ± 0.27 |
| random_200_insert | 5.19 ± 4.47 | 0.04 ± 0.04 | 0.65 ± 0.46 | 0.40 ± 0.17 | 0.44 ± 0.37 | 0.04 ± 0.03 | 0.22 ± 0.09 | 0.53 ± 0.33 |
| lgbm_50_prepend | 0.01 ± 0.02 | 0.00 ± 0.00 | 0.01 ± 0.02 | 0.13 ± 0.13 | 0.06 ± 0.06 | 0.00 ± 0.00 | 0.01 ± 0.02 | 0.25 ± 0.14 |
| natural_20_prepend | - | - | - | - | 1.50 ± 0.24 | - | - | 1.53 ± 0.50 |
| natural_50_prepend | - | - | - | - | 2.11 ± 0.74 | - | - | 1.58 ± 0.70 |
| natural_20_insert | - | - | - | - | 1.39 ± 0.13 | - | - | 1.05 ± 0.23 |
| natural_50_insert | - | - | - | - | 1.74 ± 0.53 | - | - | 1.01 ± 0.24 |


**Natural-order against random padding, same k and mode (descriptive; detection %, mean of 10 seeds, M3 and M3-natural)**

| k, mode | M3: natural vs random | M3-natural: natural vs random |
|---|---|---|
| 20 prepend | 77.2 vs 76.2 | 76.6 vs 76.1 |
| 50 prepend | 69.4 vs 65.1 | 70.4 vs 69.2 |
| 20 insert | 75.3 vs - | 76.4 vs - |


