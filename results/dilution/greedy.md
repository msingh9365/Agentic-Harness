# Window-level greedy (set 4): share of the 500 attacked April malware reports still flagged at the clean 1% threshold

Each step appends, after the last call, the one of 200 candidate benign windows (a run of benign calls of at least 512 tokens) that lowers the model's report logit most; white-box, 3 seeds of each model; running minimum of the logit (as in the earlier greedy attacks); a report stops when it is below the threshold or has reached the 64-window cap.

| step | R1-d flagged (% ± SD over seeds) | R1-b flagged (% ± SD) | R1-d active reports (mean) | R1-b active reports (mean) |
|---|---|---|---|---|
| 0 | 75.3 ± 0.1 | 71.5 ± 1.2 | 376 | 358 |
| 1 | 49.1 ± 2.7 | 44.3 ± 2.1 | 246 | 222 |
| 2 | 48.7 ± 2.6 | 44.3 ± 2.1 | 244 | 222 |
| 3 | 48.2 ± 3.1 | 44.3 ± 2.1 | 241 | 222 |
| 4 | 47.7 ± 3.9 | 44.3 ± 2.1 | 238 | 222 |
| 6 | 47.5 ± 3.9 | 44.3 ± 2.1 | 237 | 222 |
| 8 | 47.3 ± 3.9 | 44.3 ± 2.1 | 236 | 222 |
| 12 | 46.9 ± 4.2 | 44.3 ± 2.1 | 234 | 222 |
| 16 | 46.1 ± 4.5 | 44.3 ± 2.1 | 231 | 222 |
| 20 | 45.5 ± 3.9 | 44.3 ± 2.1 | 228 | 222 |
| 24 | 45.1 ± 3.6 | 44.3 ± 2.1 | 226 | 222 |
| 28 | 44.9 ± 3.4 | 44.3 ± 2.1 | 224 | 222 |
| 32 | 44.5 ± 3.2 | 44.3 ± 2.1 | 222 | 222 |

After 32 steps: R1-d minus R1-b = +0.1 points (cluster interval [-6.1, +8.9], descriptive, 3 seeds). Rule (R1-d at least R1-b - 10 points): met.

| | R1-d | R1-b |
|---|---|---|
| unedited: flagged of the 500 (%) | 75.3 | 71.5 |
| windows of the attacked reports at the end (mean over reports; per seed) | 18.2, 16.6, 18.9 | 16.6, 17.1, 17.9 |
| blocks appended per report (mean; per seed) | 15.4, 13.8, 16.1 | 13.9, 14.4, 15.1 |
| reports stopped at the 64-window cap (per seed) | [0, 0, 0] | [0, 0, 0] |
| padded-benign FPR after 8 blocks (%; per seed) | 0.00, 0.60, 0.00 | 0.20, 9.80, 0.20 |
| padded-benign FPR after 16 blocks (%; per seed) | 0.00, 0.00, 0.00 | 0.00, 0.40, 0.20 |
| padded-benign FPR after 32 blocks (%; per seed) | 0.00, 0.00, 0.00 | 0.20, 0.40, 0.40 |

Checks: unedited scores = stored April logits (max difference over the seeds: R1-d 3.8e-06, R1-b 3.8e-06); incremental greedy score = full scoring of the edited report (max difference R1-d 2.3e-06, R1-b 3.8e-06).
