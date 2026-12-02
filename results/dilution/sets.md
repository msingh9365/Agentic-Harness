# The edit sets (April, all 17,402 reports; token counts only, no model; `baseline/dilution.py`, `baseline/dil_sets.py`)

Original reports: mean 1052 tokens (median 1007), mean 2.67 windows (median 2); 6376 of 17402 (36.6%) have at most 512 tokens (one window); none has more than 10 windows. Cap: a report is cut at 32,768 tokens = 64 windows; appended windows beyond it have no effect. 'cap' = reports that end with exactly 64 windows; 'cut' = reports whose edit would give more than 64 windows (a part of the added calls is cut).

| set | calls added (mean) | windows after edit (mean / median) | windows added (mean / median) | reports at the 64-window cap | reports with added windows cut | windows cut (mean) | benign share of tokens | first 512 tokens changed (M3 window) | first 4,096 tokens changed (M4 window) |
|---|---|---|---|---|---|---|---|---|---|
| unedited | 0 | 2.7 / 2 | 0.0 / 0 | 0 (0.0%) | 0 (0.0%) | 0.00 | 0.0% | 0.0% | 0.0% |
| app_rnd_200 | 200 | 4.9 / 5 | 2.3 / 2 | 0 (0.0%) | 0 (0.0%) | 0.00 | 62.0% | 36.6% | 99.9% |
| app_rnd_500 | 500 | 8.6 / 8 | 6.0 / 6 | 0 (0.0%) | 0 (0.0%) | 0.00 | 77.7% | 36.6% | 99.9% |
| app_rnd_1000 | 1000 | 14.6 / 14 | 12.0 / 12 | 0 (0.0%) | 0 (0.0%) | 0.00 | 86.6% | 36.6% | 99.9% |
| app_rnd_2000 | 2000 | 26.7 / 26 | 24.0 / 24 | 0 (0.0%) | 0 (0.0%) | 0.00 | 92.5% | 36.6% | 99.9% |
| app_rnd_4000 | 4000 | 50.8 / 51 | 48.1 / 48 | 0 (0.0%) | 0 (0.0%) | 0.00 | 96.0% | 36.6% | 99.9% |
| app_nat_200 | 200 | 4.8 / 5 | 2.1 / 2 | 0 (0.0%) | 0 (0.0%) | 0.00 | 60.3% | 36.6% | 99.9% |
| app_nat_500 | 500 | 8.0 / 8 | 5.3 / 5 | 0 (0.0%) | 0 (0.0%) | 0.00 | 76.0% | 36.6% | 99.9% |
| app_nat_1000 | 1000 | 13.4 / 13 | 10.7 / 11 | 0 (0.0%) | 0 (0.0%) | 0.00 | 85.4% | 36.6% | 99.9% |
| app_nat_2000 | 2000 | 24.2 / 24 | 21.5 / 22 | 0 (0.0%) | 0 (0.0%) | 0.00 | 91.7% | 36.6% | 99.9% |
| app_nat_4000 | 4000 | 45.8 / 46 | 43.2 / 43 | 0 (0.0%) | 0 (0.0%) | 0.00 | 95.6% | 36.6% | 99.9% |
| int_rnd | 267 | 5.8 / 5 | 3.1 / 3 | 0 (0.0%) | 0 (0.0%) | 0.00 | 67.4% | 36.6% | 100.0% |
| int_nat | 267 | 5.5 / 5 | 2.9 / 3 | 0 (0.0%) | 0 (0.0%) | 0.00 | 65.8% | 36.6% | 100.0% |
| pa_rnd | 1100 | 15.8 / 16 | 13.2 / 13 | 0 (0.0%) | 0 (0.0%) | 0.00 | 87.6% | 100.0% | 100.0% |
| pa_nat | 1100 | 14.5 / 14 | 11.9 / 12 | 0 (0.0%) | 0 (0.0%) | 0.00 | 86.5% | 100.0% | 100.0% |

Windows added by set 1 (append), mean over all reports: app_rnd_200 2.3, app_rnd_500 6.0, app_rnd_1000 12.0, app_rnd_2000 24.0, app_rnd_4000 48.1, app_nat_200 2.1, app_nat_500 5.3, app_nat_1000 10.7, app_nat_2000 21.5, app_nat_4000 43.2

M3 reads the first 512 tokens: an edit after the last call changes its input only for the reports that have fewer than 512 tokens in front of the edit (the 'first 512 tokens changed' column of the append sets). M4 reads the first 4,096 tokens: the same for reports shorter than that.
