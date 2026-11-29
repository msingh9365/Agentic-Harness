# R1-improve (Job A): can a windowed-M3 variant remove R1's clean-accuracy cost?

## Summary in plain English

**The problem.** R1 is M3 trained on every 512-token window of a report, and a report's score is its highest window score. It fixes the 512-token cliff (100 harmless calls in front blind M3, not R1). But on clean April data it was about 4.5 points of pAUC@1e-2 below M3 (not resolved, 0 of 10 seeds above), 8.4 points below on behaviour it had never seen, and it caught 73.6% of malware at the clean 1% threshold instead of 79.0%. R1 also reused M3's learning rate without tuning it.

**What I tried (January only, two folds, 3 seeds, 15 cells).** (b-lr) R1 with a smaller learning rate; (c) start from an M3 that was trained on the fold's training part only, then train with R1's loss; (d) a different way to turn window scores into a report score: instead of the maximum, a "soft maximum" (log-mean-exp, tau = 1). The soft maximum is the average of the window scores in exp-space, so a report does not get a higher score just because it has more windows. Everything was written down before the first training run (`NOTES.md`).

**What the rule picked.** Only one of the 15 cells passed the robustness guard on fold 9: **(d), learning rate 1e-3, after 2 epochs**. It also passed on fold 4, and it beat R1 by at least 2 points of validation pAUC on both folds (+2.6 on fold 9, +18.7 on fold 4), so the rule says "improvement found" and I ran the final step. Read this with care: on fold 9 the gain is small next to the seed noise (2 of 3 seeds up), and on fold 4 most of the gain comes from R1 itself being unstable there (one of its three seeds got 0.38 while the others got 0.53 and 0.62; (d) got 0.68 to 0.72 in all three). So what the folds really show is "(d) is at least as good as R1, and much steadier on fold 4 (on fold 9 the seed spread was about the same)", not a big accuracy jump. The warm start (c) did not work at all: it stayed M3-like (validation pAUC about 0.46) and lost robustness. A smaller learning rate for R1 (b-lr) was worse than R1.

**What it means on April (10 seeds, one look at April for this cell).**
- **The clean gap to M3 is closed in pAUC@1e-2**: 70.2 for (d) against 70.5 for M3 and 66.0 for R1. Difference to M3 -0.2 points (cluster interval -6.7 to +6.1, 4 seeds up / 6 down): not resolved, and a long way from "resolved equal". Difference to R1 +4.3 points, 10 of 10 seeds up, but the cluster interval (-1.2 to +12.1) contains 0, so by the pre-registered rule it is **not resolved** either.
- **Not everything is back to M3.** AUC is 0.949 against 0.969 for M3 (R1: 0.929), and detection at the clean 1% threshold is 77.7% against 79.0% (R1: 73.6%); neither difference to M3 is resolved, but both point down.
- **Unseen behaviour is still weaker than M3**: pAUC 62.7 against 65.0 for M3 (-2.2, not resolved; R1 was -8.4). On seen behaviour (d) is above M3 (+3.7, resolved).
- **Robustness is kept, and slightly better than R1**: after 100 random calls are put in front, (d) catches 75.3%, M3 6.5%, R1 69.3% (d - M3 +68.9 points, resolved; d - R1 +6.0, resolved at the edge of the interval). LightGBM-50 prepend: 69.6 vs M3 35.1 vs R1 65.4. The adaptive attack (50 random calls at the start of every window): 70.5 vs 65.1 vs 64.0 (d - M3 not resolved; d - R1 +6.5, resolved). Padded benign reports cause at most about 1.4% false alarms and at most +0.7 points more than M3 (resolved up under long prepends and the LightGBM sets, as for R1).
- **White-box greedy attack** (3 seeds, 500 reports, 50 steps, 1% threshold): still flagged 50.3 ± 8.2% for (d) against 49.5 ± 2.9% for R1; M3 2.5% (quoted from the R1 job).

**Bottom line.** (d) looks like a better R1: it keeps what R1 fixes, was steadier on fold 4, and its clean pAUC is back at M3's level in the point estimate. It is not proved equal to M3 (the intervals are wide, AUC and detection at 1% are still about 1 to 2 points lower, unseen behaviour is still lower), and the evidence that picked it on January is thin. I would treat it as a candidate to replace R1, not as a finished fix.

## What was done (steps)

| step | what | result |
|---|---|---|
| 0 | CPU diagnostic on stored fold-9 validation logits (`diag_windows.md`) | no sign that long benign reports cause R1's extra false alarms; only 5 of 3,161 benign validation reports have more than 8 windows, so it cannot be tested on January. On fold 9 R1 is *above* M3 (0.586 vs 0.466), the opposite of April |
| 1 | fold 9 (66,580 / 8,718), 5 configurations x 3 seeds x 3 epochs (`selection_fold9.md`, `runs_fold9/`) | 1 eligible cell: d, lr 1e-3, epoch 2 |
| 2 | fold 4 (67,831 / 7,467), d lr 1e-3 and R1-b reference, 3 seeds (`selection_fold4.md`, `epochs_fold4.md`, `choice.json`) | improvement by the pre-registered rule |
| 3 | all January, 10 seeds, 2 epochs; April scored once (`clean_tables.md`, `seen_unseen.md`, `attacks.md`, `contrasts.md`, `results.json`) | see above |

## Step 1 (fold 9, validation only; reference = stored R1-b seeds 0-2, epoch 2: pAUC 0.5876, R20 0.659, R100 0.6025)

Full table with every cell: `selection_fold9.md`. Best epoch of each configuration by validation pAUC (mean of 3 seeds):

| configuration | epoch | val pAUC@1e-2 | R20 | R100 | status |
|---|---|---|---|---|---|
| R1-b (reference) | 2 | 0.588 ± 0.055 | 0.659 | 0.602 | reference |
| b, lr 5e-4 | 1 | 0.578 | 0.583 | 0.512 | not eligible (robustness guard) |
| c (warm start), lr 5e-4 | 3 | 0.462 | 0.495 | 0.463 | not eligible; M3 init itself 0.464 |
| c (warm start), lr 1e-3 | 3 | 0.483 | 0.492 | 0.460 | not eligible |
| d, lr 5e-4 | 1 | 0.650 | 0.617 | 0.542 | not eligible (R20 0.617 < 0.639) |
| **d, lr 1e-3** | **2** | **0.614 ± 0.050** | **0.673** | **0.627** | **eligible; only cell** |

Paired by seed, (d, lr 1e-3, epoch 2) minus R1-b: +0.026 pAUC, 2 of 3 seeds up. The M3 init (first-window score, fold-9 training part) has validation pAUC 0.464 (the epoch-study M3 has 0.466) and R100 0.12, so it shows the 512-token cliff as it should.

## Step 2 (fold 4)

| cell | val pAUC@1e-2 (per seed) | R20 | R100 |
|---|---|---|---|
| R1-b, lr 1e-3, epoch 2 | 0.508 ± 0.121 (0.534, 0.615, 0.376) | 0.763 | 0.722 |
| **d, lr 1e-3, epoch 2** | **0.695 ± 0.018 (0.686, 0.683, 0.716)** | 0.815 | 0.797 |

Gains over R1-b: +0.026 (fold 9) and +0.187 (fold 4), both >= 0.02: "improvement" by the rule (`choice.json`). Fold-4 R1-b at epoch 3 is 0.645 (the reference epoch was fixed beforehand as epoch 2, so the gain is as large as it is partly because of where R1's unstable epoch sits; `epochs_fold4.md`).

## Step 3: clean April (10 seeds each, all models trained on all 75,298 January reports; April opened once for this cell)

| model | TPR@1e-3 | TPR@1e-2 (= detection at the clean 1% threshold) | AUC | F1 at logit 0 | pAUC@1e-2 |
|---|---|---|---|---|---|
| M3 | 0.567 ± 0.047 | 0.790 ± 0.019 | 0.9693 | 0.913 | 0.705 ± 0.025 |
| R1-b | 0.545 ± 0.042 | 0.736 ± 0.015 | 0.9290 | 0.870 | 0.660 ± 0.016 |
| **R1-d** | 0.574 ± 0.056 | 0.777 ± 0.014 | 0.9487 | 0.892 | **0.702 ± 0.023** |

| difference (points) | pAUC@1e-2 | cluster 95% CI | seeds up / down | outcome |
|---|---|---|---|---|
| R1-d - M3 | -0.24 | [-6.70, +6.10] | 4 / 6 | not resolved |
| R1-d - R1-b | +4.28 | [-1.20, +12.14] | 10 / 0 | not resolved (stratified CI [+3.18, +5.29] excludes 0, but the pre-registered rule uses the cluster interval) |

Other metrics against M3: TPR@1e-2 -1.3 [-8.2, +5.7], AUC -2.1 [-4.7, +0.2], TPR@1e-3 +0.7 [-15.3, +12.1] (all descriptive; `clean_tables.md`). Per family, R1-d recovers most of R1's keylogger loss (69.7% vs R1-b 45.6%, M3 88.7%) but not all; ransomware 64.5% vs M3 72.2%.

### Seen / unseen (pAUC@1e-2; sequences seen or not seen in all of January; `seen_unseen.md`)

| | seen (6,329 reports) | unseen (11,073 reports) |
|---|---|---|
| M3 | 0.824 | 0.650 |
| R1-b | 0.859 | 0.565 |
| R1-d | 0.861 | 0.627 |
| R1-d - M3 | +3.68 [+0.20, +10.02] (8 up / 2 down), resolved better | -2.24 [-10.48, +7.63] (3 up / 7 down), not resolved |
| R1-d - R1-b | +0.14 [-1.17, +1.55] | +6.19 [-1.99, +16.71] (10 up / 0 down), not resolved |

### Attacks (detection at the 1% threshold, %, 10 seeds; padded-benign FPR in `attacks.md`)

| set | M3 | R1-b | R1-d | R1-d - M3 (cluster CI) | R1-d - R1-b (cluster CI) |
|---|---|---|---|---|---|
| unedited | 79.0 | 73.6 | 77.7 | -1.3 [-8.2, +5.7] | +4.1 [-0.7, +10.1] |
| random 50 prepend | 65.1 | 69.9 | 74.0 | +9.0 [+1.8, +16.8] | +4.1 [+0.3, +9.0] |
| random 100 prepend | 6.5 | 69.3 | 75.3 | +68.9 [+58.0, +77.1] | +6.0 [+0.1, +14.7] |
| random 200 prepend | 6.4 | 69.9 | 74.1 | +67.7 [+56.4, +76.2] | +4.2 [-0.2, +10.0] |
| random 200 insert | 44.3 | 50.5 | 54.2 | +9.9 [+5.0, +15.0] | +3.7 [-0.9, +10.7] |
| LightGBM 50 prepend | 35.1 | 65.4 | 69.6 | +34.4 [+22.0, +45.7] | +4.1 [-0.2, +10.4] |
| adaptive (50 calls at the start of every window) | 65.1 | 64.0 | 70.5 | +5.4 [-1.1, +11.9] | +6.5 [+0.8, +14.4] |
| white-box greedy, 50 steps (3 seeds) | 2.5 (quoted, 10 seeds) | 49.5 ± 2.9 | 50.3 ± 8.2 | - | - |

Padded-benign FPR of R1-d stays between 0.3% and 1.4% in every set (R1-d - M3 at most +0.7 points, resolved up under 75 to 200 prepended calls and the two LightGBM sets, resolved down under the adaptive set; R1-d is 0.0 to 0.3 points below R1-b, resolved only for random 200 prepend and 200 insert).

### Checks
Unedited scores reproduce the stored April logits for all three models (max difference 7.6e-6, `assemble_checks.json`; white-box seeds 0-2 of R1-d: 3.8e-6); no R1-d seed with April AUC < 0.6 (lowest 0.940); split hash, padding pool disjoint from validation, and the first-window = standard-512-token-row check ran at the start of every training process (500 validation reports each; a mismatch would have written `STOP.txt`, none exists); the pre-registered cell in `choice.json` is the only cell the final mode accepts.

## Limits

- **Thin selection evidence.** The fold-9 gain (+2.6 points, 2 of 3 seeds up) is smaller than the seed spread (SD about 0.05); the fold-4 gain is mostly R1-b's one unstable seed. Only one of 15 cells passed the guard, so there was little room for picking a lucky cell, but 3 seeds and 2 folds are few. The rule did what it said; it did not prove (d) is better than R1 in general.
- **January does not show the April gap** (R1-b is above M3 on fold 9), so the selection could not target the thing the job is about. That (d)'s April pAUC is back at M3's level is a point estimate seen once; every April interval for the clean contrast contains 0.
- **The clean gap is not fully closed.** AUC (0.949 vs 0.969), detection at the clean 1% threshold (77.7 vs 79.0) and unseen-behaviour pAUC (62.7 vs 65.0) are still lower than M3's; none is resolved, none is shown equal.
- **The soft maximum dilutes a bad window.** (d) was tested against prepending (up to 200 calls), insertion, LightGBM-ranked calls, the all-windows adaptive set and a 50-step greedy white-box attack. It was not tested against an attacker who adds many harmless windows after or between the malicious ones (that lowers a mean-like score by design; the score of a report with n windows can drop by up to log n, at most about 4.2 at the 64-window cap). The white-box result is 3 seeds with a large spread (±8.2).
- The M3 white-box number is quoted from the earlier job, not recomputed here. The M3 and R1-b attack scores are the earlier kernels' scores (re-assembled; unedited rows equal the stored logits).
- One tokenizer, one training budget (2 epochs), windows capped at 64, one April.
- The "> 8 windows" benign false-alarm column rests on 5 (fold 9) and 1 (fold 4) benign validation reports and was not used for any choice.

## Accounts and deviations

All kernels of this job ran on `msingh9365`. Queue-rule copies on `manishsinghxdev` were pushed for the first two smoke kernels and for `nebula-r1i-f9-b` and deleted when the originals finished; `manishsinghxdev` was also read (never written) to download two stored outputs (`nebula-es-a`, `nebula-r1-score-a`). `results/order_tests/README.md` (listed as reading material) does not exist on the base branch. See `STATUS.md` and the Deviations of `NOTES.md`.

## Files

`NOTES.md` (pre-registration, committed before the first training run), `STATUS.md` (accounts, kernels, times), `diag_windows.md`, `selection_fold9.md`, `selection_fold4.md`, `epochs_fold4.md`, `choice.json`, `step1.json`, `ref_r1b_fold9.json`, `runs_fold9/`, `runs_fold4/` (per-seed JSON and validation logits), `clean_tables.md`, `seen_unseen.md` / `.json`, `attacks.md`, `attack_results.json`, `attack_cluster_ci.json`, `fig_detection_vs_k.png`, `contrasts.md` / `.json`, `results.json`, `bootstrap_stratified.json`, `logits_r1d.npz` (April logits, scores only), `scores/` (R1-d attack scores and white-box arrays, scores only), `assemble_checks.json`. Code: `baseline/r1i.py`, `r1i_select.py`, `r1i_diag.py`, `r1i_eval.py`, `r1i_assemble.py` (tests in `baseline/tests/test_r1i*.py`); `r1_attack.py`, `r1_wb.py` and `gs_seen_unseen.py` got an option for the new pooling, defaults unchanged.
