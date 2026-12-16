# Job J: April results (April opening 38)

Macro-F1 etc. in points (x100), mean over 10 seeds (LGBM-MC: one deterministic model). Intervals: 95% bootstrap of the seed-mean difference, 1,000 resamples.

## Q1 / Q2: macro-F1 (8 classes)

| set | MC-M1 | MC-M3 | LGBM-MC | MC-M1 ens | MC-M3 ens | malware-only MC-M1 / MC-M3 / LGBM |
|---|---|---|---|---|---|---|
| clean/all (n 17,402) | 63.0 ± 4.7 | 65.9 ± 3.2 | 48.9 | 64.2 | 69.9 | 61.6 / 66.0 / 48.2 |
| clean/seen (n 6,329) | 65.4 ± 7.9 | 62.7 ± 6.1 | 64.4 | 64.2 | 68.9 | 64.2 / 63.0 / 63.9 |
| clean/unseen (n 11,073) | 56.6 ± 4.1 | 60.6 ± 3.5 | 37.8 | 59.5 | 65.3 | 54.9 / 60.3 / 38.8 |
| random_20_prepend/all (n 17,402) | 20.0 ± 1.1 | 61.3 ± 3.6 | 35.0 | 20.4 | 68.6 | 21.8 / 62.5 / 46.7 |
| random_100_prepend/all (n 17,402) | 17.7 ± 0.8 | 16.0 ± 1.0 | 12.0 | 17.6 | 16.1 | 21.1 / 15.3 / 35.1 |

## Contrasts of macro-F1 (points)

| contrast | set | difference | stratified CI | cluster CI | seeds up / down | resolved |
|---|---|---|---|---|---|---|
| MC-M3-MC-M1 | clean/all | +2.9 | [+2.4, +3.5] | [-4.4, +7.8] | 8 / 2 | no |
| LGBM-MC-MC-M1 | clean/all | -14.1 | [-14.9, -13.1] | [-20.8, -3.9] | 0 / 10 | **yes** |
| LGBM-MC-MC-M3 | clean/all | -17.0 | [-17.9, -16.1] | [-23.5, -4.4] | 0 / 10 | **yes** |
| MC-M3-MC-M1 | clean/seen | -2.8 | [-3.8, -1.6] | [-8.3, +3.1] | 4 / 6 | no |
| LGBM-MC-MC-M1 | clean/seen | -1.0 | [-2.8, +0.9] | [-9.6, +13.2] | 7 / 3 | no |
| LGBM-MC-MC-M3 | clean/seen | +1.7 | [-0.1, +3.6] | [-6.3, +15.3] | 6 / 4 | no |
| MC-M3-MC-M1 | clean/unseen | +4.0 | [+3.4, +4.6] | [-5.4, +9.2] | 8 / 2 | no |
| LGBM-MC-MC-M1 | clean/unseen | -18.9 | [-19.8, -17.8] | [-25.5, -6.3] | 0 / 10 | **yes** |
| LGBM-MC-MC-M3 | clean/unseen | -22.8 | [-23.9, -21.8] | [-29.5, -7.6] | 0 / 10 | **yes** |
| MC-M3-MC-M1 | random_20_prepend/all | +41.2 | [+40.6, +41.9] | [+31.3, +46.5] | 10 / 0 | **yes** |
| LGBM-MC-MC-M1 | random_20_prepend/all | +15.0 | [+14.0, +16.0] | [+11.9, +19.9] | 10 / 0 | **yes** |
| LGBM-MC-MC-M3 | random_20_prepend/all | -26.2 | [-27.3, -25.1] | [-32.7, -13.3] | 0 / 10 | **yes** |
| MC-M3-MC-M1 | random_100_prepend/all | -1.7 | [-2.0, -1.3] | [-4.6, +1.1] | 1 / 9 | no |
| LGBM-MC-MC-M1 | random_100_prepend/all | -5.7 | [-6.4, -5.0] | [-8.8, -1.8] | 0 / 10 | **yes** |
| LGBM-MC-MC-M3 | random_100_prepend/all | -4.0 | [-4.6, -3.4] | [-6.1, -1.4] | 0 / 10 | **yes** |

## Per class, clean/all (recall / precision / F1, points)

| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|---|
| benign | 8,003 | 96.3 / 76.6 / 85.3 | 82.6 / 89.3 / 85.4 | 94.9 / 70.0 / 80.6 |
| backdoor | 1,940 | 79.3 / 97.8 / 87.5 | 72.9 / 90.8 / 80.7 | 80.5 / 98.5 / 88.6 |
| coinminer | 1,684 | 59.8 / 77.4 / 67.0 | 62.2 / 74.8 / 67.5 | 18.9 / 25.3 / 21.6 |
| dropper | 252 | 51.8 / 29.1 / 36.8 | 51.9 / 18.1 / 25.5 | 56.0 / 46.7 / 50.9 |
| keylogger | 1,041 | 23.6 / 42.5 / 28.3 | 85.5 / 65.4 / 73.1 | 13.3 / 14.1 / 13.7 |
| ransomware | 2,139 | 60.1 / 94.2 / 73.2 | 73.2 / 73.0 / 70.8 | 53.8 / 99.1 / 69.8 |
| rat | 1,258 | 43.5 / 82.7 / 51.8 | 50.2 / 61.6 / 53.6 | 5.0 / 96.9 / 9.5 |
| trojan | 1,085 | 75.2 / 73.5 / 73.7 | 76.5 / 65.9 / 70.4 | 59.5 / 53.6 / 56.4 |

## Per class, clean/seen (recall / precision / F1, points)

| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|---|
| benign | 8,003 | 98.2 / 89.2 / 93.4 | 88.5 / 95.3 / 91.7 | 98.0 / 88.4 / 92.9 |
| backdoor | 1,940 | 94.8 / 99.0 / 96.8 | 89.6 / 96.3 / 92.8 | 93.3 / 100.0 / 96.5 |
| coinminer | 1,684 | 72.8 / 78.4 / 74.0 | 72.3 / 47.4 / 56.3 | 85.4 / 40.2 / 54.7 |
| dropper | 252 | 58.4 / 65.6 / 60.7 | 57.4 / 39.5 / 45.4 | 78.9 / 58.3 / 67.0 |
| keylogger | 1,041 | 32.8 / 49.8 / 34.2 | 76.2 / 62.9 / 66.9 | 34.1 / 98.3 / 50.6 |
| ransomware | 2,139 | 53.0 / 85.1 / 64.0 | 59.7 / 50.8 / 51.3 | 57.4 / 97.4 / 72.2 |
| rat | 1,258 | 24.9 / 50.0 / 27.2 | 23.0 / 47.1 / 27.4 | 12.1 / 100.0 / 21.6 |
| trojan | 1,085 | 74.8 / 72.6 / 72.9 | 79.1 / 62.7 / 69.5 | 45.8 / 84.0 / 59.3 |

## Per class, clean/unseen (recall / precision / F1, points)

| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|---|
| benign | 8,003 | 94.8 / 69.1 / 79.9 | 78.2 / 84.8 / 80.6 | 92.6 / 60.2 / 72.9 |
| backdoor | 1,940 | 39.1 / 90.1 / 53.4 | 29.4 / 65.4 / 39.3 | 47.1 / 91.4 / 62.2 |
| coinminer | 1,684 | 57.1 / 77.8 / 65.5 | 60.1 / 88.7 / 71.3 | 5.2 / 11.1 / 7.1 |
| dropper | 252 | 41.7 / 14.6 / 20.8 | 43.5 / 9.1 / 14.2 | 21.0 / 21.9 / 21.4 |
| keylogger | 1,041 | 21.8 / 43.8 / 27.2 | 87.4 / 67.4 / 75.1 | 9.1 / 8.6 / 8.9 |
| ransomware | 2,139 | 61.1 / 95.6 / 74.4 | 75.0 / 77.2 / 73.9 | 53.3 / 99.4 / 69.4 |
| rat | 1,258 | 50.6 / 82.1 / 57.7 | 60.6 / 62.2 / 59.6 | 2.3 / 91.3 / 4.5 |
| trojan | 1,085 | 75.3 / 74.4 / 74.2 | 75.6 / 67.4 / 70.7 | 64.7 / 48.9 / 55.7 |

## Per class, random_20_prepend/all (recall / precision / F1, points)

| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|---|
| benign | 8,003 | 96.0 / 50.9 / 66.5 | 77.2 / 86.3 / 81.1 | 99.5 / 54.7 / 70.6 |
| backdoor | 1,940 | 39.0 / 90.3 / 54.1 | 66.0 / 86.5 / 74.7 | 55.5 / 99.4 / 71.2 |
| coinminer | 1,684 | 1.9 / 16.3 / 3.0 | 61.3 / 71.7 / 65.7 | 8.9 / 54.0 / 15.3 |
| dropper | 252 | 3.4 / 4.4 / 3.4 | 46.7 / 15.7 / 22.6 | 11.9 / 50.0 / 19.2 |
| keylogger | 1,041 | 0.2 / 6.8 / 0.5 | 81.5 / 59.1 / 67.5 | 5.7 / 61.5 / 10.4 |
| ransomware | 2,139 | 15.3 / 76.9 / 25.2 | 66.2 / 74.0 / 67.7 | 22.4 / 96.0 / 36.3 |
| rat | 1,258 | 0.1 / 3.9 / 0.2 | 51.9 / 52.9 / 51.1 | 3.5 / 75.9 / 6.7 |
| trojan | 1,085 | 6.0 / 14.9 / 7.6 | 71.8 / 52.4 / 59.6 | 43.2 / 61.1 / 50.6 |

## Per class, random_100_prepend/all (recall / precision / F1, points)

| class | April n (whole April) | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|---|
| benign | 8,003 | 94.6 / 48.5 / 64.0 | 69.4 / 48.1 / 56.3 | 100.0 / 46.8 / 63.8 |
| backdoor | 1,940 | 28.7 / 95.8 / 44.1 | 28.2 / 91.1 / 42.9 | 6.4 / 100.0 / 12.1 |
| coinminer | 1,684 | 1.0 / 7.4 / 1.4 | 0.7 / 8.4 / 1.2 | 0.2 / 50.0 / 0.5 |
| dropper | 252 | 2.7 / 3.6 / 2.7 | 5.6 / 1.6 / 2.1 | 1.2 / 60.0 / 2.3 |
| keylogger | 1,041 | 0.7 / 14.1 / 1.2 | 5.0 / 6.9 / 4.5 | 0.8 / 66.7 / 1.5 |
| ransomware | 2,139 | 13.8 / 78.2 / 23.1 | 6.2 / 16.2 / 7.6 | 2.2 / 94.1 / 4.4 |
| rat | 1,258 | 0.2 / 4.5 / 0.3 | 5.5 / 7.4 / 5.2 | 0.0 / 0.0 / 0.0 |
| trojan | 1,085 | 3.4 / 15.0 / 4.4 | 12.3 / 6.8 / 7.9 | 6.1 / 63.5 / 11.1 |

## Confusion matrices, clean/all (row = true class, % of the row, mean over seeds)

**MC-M1**

| true \ predicted | benign | backdoor | coinminer | dropper | keylogger | ransomware | rat | trojan |
|---|---|---|---|---|---|---|---|---|
| benign | 96 | 0 | 1 | 0 | 1 | 1 | 1 | 1 |
| backdoor | 13 | 79 | 0 | 2 | 0 | 0 | 0 | 5 |
| coinminer | 18 | 0 | 60 | 9 | 4 | 1 | 4 | 4 |
| dropper | 29 | 1 | 1 | 52 | 0 | 1 | 0 | 16 |
| keylogger | 65 | 0 | 3 | 2 | 24 | 0 | 2 | 3 |
| ransomware | 32 | 0 | 3 | 2 | 1 | 60 | 0 | 1 |
| rat | 11 | 0 | 11 | 2 | 30 | 0 | 44 | 2 |
| trojan | 20 | 1 | 0 | 3 | 0 | 1 | 0 | 75 |

**MC-M3**

| true \ predicted | benign | backdoor | coinminer | dropper | keylogger | ransomware | rat | trojan |
|---|---|---|---|---|---|---|---|---|
| benign | 83 | 0 | 0 | 3 | 1 | 8 | 1 | 3 |
| backdoor | 6 | 73 | 6 | 2 | 3 | 2 | 6 | 3 |
| coinminer | 9 | 2 | 62 | 9 | 5 | 3 | 7 | 3 |
| dropper | 14 | 0 | 4 | 52 | 0 | 4 | 2 | 24 |
| keylogger | 4 | 0 | 2 | 2 | 86 | 1 | 4 | 2 |
| ransomware | 13 | 1 | 3 | 8 | 1 | 73 | 1 | 2 |
| rat | 5 | 6 | 10 | 3 | 22 | 1 | 50 | 3 |
| trojan | 12 | 1 | 0 | 4 | 2 | 1 | 3 | 77 |

**LGBM-MC**

| true \ predicted | benign | backdoor | coinminer | dropper | keylogger | ransomware | rat | trojan |
|---|---|---|---|---|---|---|---|---|
| benign | 95 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| backdoor | 16 | 80 | 0 | 0 | 0 | 0 | 0 | 3 |
| coinminer | 44 | 0 | 19 | 3 | 17 | 0 | 0 | 18 |
| dropper | 30 | 0 | 3 | 56 | 0 | 0 | 0 | 11 |
| keylogger | 82 | 0 | 4 | 0 | 13 | 0 | 0 | 1 |
| ransomware | 32 | 0 | 13 | 0 | 0 | 54 | 0 | 0 |
| rat | 19 | 0 | 20 | 1 | 44 | 0 | 5 | 11 |
| trojan | 33 | 0 | 0 | 7 | 0 | 0 | 0 | 60 |

## Q4: the 8-class model as a detector (clean April; descriptive)

| model | pAUC@1e-2 8-class | pAUC@1e-2 binary final | diff | cluster CI | seeds up / down | detection at 1% FPR 8-class / binary |
|---|---|---|---|---|---|---|
| M1 | 56.6 | 68.6 | -12.1 | [-23.2, -2.6] | 0 / 10 | 66.1 / 79.1 |
| M3 | 49.6 | 70.5 | -20.9 | [-29.0, -13.2] | 0 / 10 | 62.4 / 79.0 |
| LGBM-MC | 41.4 | (C1' binary: 48.3) | | | | 57.7 |
