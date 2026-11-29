# R1-IMPROVE (Job A): can a windowed-M3 variant remove R1's clean-accuracy cost? — PRE-REGISTRATION

Written and committed BEFORE the first training run of this job. Branch `gpu-r1-improve` (from `nebula-baseline`). Everything below is fixed; anything that deviates is written in "Deviations" at the end, with the reason.

## 0. Question, in plain words

R1 (M3 + attention pooling + balanced padding, trained on every 512-token window, report score = highest window logit; variant b, lr 1e-3, 2 epochs; NOTES 30.3/30.12/30.13) removes the 512-token cliff but on clean April it is about 4.5 pAUC@1e-2 points below M3 (not resolved, 0 of 10 seeds up), 8.4 points below on unseen sequences, and detects 73.6% instead of 79.0% at the clean 1% threshold. R1 reused M3's learning rate without tuning it. Question: does a variant close the clean gap and keep the robustness, with every choice made on **January only**?

## 1. Hard rules (as in the brief)

- Kaggle tokens are never printed, logged or committed. Datasets and kernels are private.
- **One Kaggle account for this job: `msingh9365`** (it already holds every input dataset: `gs-fix-inputs`, `nebula-groupsplit`, `gs-r1-w`, `gs-fix-models`, `es-folds`). Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on the other account (`manishsinghxdev`); the first to finish is kept, the other is deleted, both recorded in `STATUS.md`.
- Edited (padded) reports exist only in memory. Scores are saved; edited reports and tokens never.
- **No April number is used for any choice.** Steps 0 to 2 compute no April number and open no April label or logit. April is scored once, at the very end (Step 3), only for the chosen cell, only if an improvement is found.
- No malware is run or modified. The authors' package is changed only through the existing `patches/`.
- A failed check writes `STOP.txt` (reason) in this folder and stops that branch of work.

## 2. Fixed settings (all variants)

Model: `pe.build_chunks(pe_mode="paper", pool_mode="attn")`, 50,001-row embedding, corrected tokenizer `bpe50k_fix`. Optimiser: AdamW, weight decay 1e-2, gradient clip 0.5, dropout 0.3, constant lr, batch 96 reports (micro-batches of 24 with gradient accumulation, halved on CUDA out-of-memory), as `baseline/r1.py` variant (b). Balanced padding: p 0.5, k ~ U{1..50}, insert / prepend 50/50, replace, stream 7000, applied to the whole call list BEFORE windowing; padding pool = benign reports with >= 1 call of the fold's TRAINING part (fold 9: 21,507, asserted). Windows: stride 512, the last zero-padded, at most 64 windows. Seeds 0, 1, 2. One 3-epoch run per (configuration, seed); validation is evaluated after each of epochs 1, 2, 3 (so a "cell" = configuration x epoch, and its three seeds share one run).

Code: `baseline/r1i.py` (new; `baseline/r1.py` is imported, not changed), `baseline/r1i_select.py` (the rule below), `baseline/r1i_diag.py` (Step 0).

## 3. Step 0 (done before this file was committed; CPU; no training; does not change the grid)

`diag_windows.md`: benign fold-9 validation reports binned by window count, share above each model's own validation 1% threshold, R1 (variant b, epoch 2, seeds 0-4, stored validation logits of `nebula-r1-sel-b`) vs M3 (epoch-study M3 trained on the fold-9 training part, epoch 3, seeds 0-4, stored validation logits of `nebula-es-a`). Result in one line: no sign that long benign reports drive R1's false alarms, but only 5 of 3,161 benign validation reports have > 8 windows, so the question is nearly untestable on January; and on January fold 9 R1-b is ABOVE M3 in pAUC (0.586 vs 0.466), the opposite of April. This second fact is a limit of the whole job (section 9).

## 4. Variants

All use the model, recipe and padding of section 2; they differ in the initial weights, the learning rate and how the window logits z_1..z_n (n = number of windows of the padded report) become the report logit z_r.

| name | init | pooling over windows (training AND scoring) | lr grid |
|---|---|---|---|
| **R1-b (reference, NOT retrained on fold 9)** | random | z_r = max_j z_j (multiple-instance BCE) | 1e-3 (epoch 2 is R1) |
| **b-lr** | random | max | **5e-4** |
| **c** (warm start) | M3 trained on the fold's TRAINING part only (final M3 recipe: lr 1e-3, 3 epochs, first 512-token window of the padded report, authors' ModelTrainer, same seed; its validation pAUC is recorded) | max (multiple-instance BCE) | **5e-4, 1e-3** |
| **d** (log-mean-exp) | random | z_r = tau * log( (1/n) * sum_j exp(z_j / tau) ), **tau = 1**, BCE on z_r; computed as m + log(sum exp(z_j - m)) - log n with m = max_j z_j (detached) | **5e-4, 1e-3** |

Never the final M3 as init in the selection (it saw the validation reports). For fold 4 the M3 init is trained on the fold-4 training part. The M3 init of seed s is trained once and used for both lrs of c.

Grid (fold 9) = 5 configurations {b-lr 5e-4; c 5e-4; c 1e-3; d 5e-4; d 1e-3} x seeds 0, 1, 2 x epochs 1-3 = 15 cells of 3 seeds. Reference on fold 9 = the stored R1-b runs (`nebula-r1-sel-b`, seeds 0, 1, 2, epoch 2, lr 1e-3), numbers copied unchanged into `ref_r1b_fold9.json`; the 5-seed numbers of `selection_tables.md` are shown next to them for context only.

**Implementation details fixed before any training run.** (i) For c the fine-tuning epochs e = 1, 2, 3 use the padding stream and the batch-order stream of epoch e + 3 (the M3 init used epochs 1-3), so the fine-tuning sees new padding draws; b and d use epochs 1-3, exactly as the stored R1-b runs. (ii) The fine-tuning of c starts a fresh AdamW (moments reset). (iii) The same seed gives the same random initial weights as the stored R1-b run of that seed (b-lr 5e-4 is therefore a paired comparison with R1-b). (iv) The M3 init uses the first 512-token window of the padded report only, lr 1e-3, 3 epochs, the authors' trainer, and the same padding pool as the fine-tuning (not the pool of the epoch-study M3). (v) Automatic check at the start of every process: the first window of 500 random validation reports equals the standard 512-token row of the token array (otherwise `STOP.txt`); the padding pool is disjoint from the validation part; the split hash is asserted. (vi) `baseline/tests/test_r1i.py` (CPU) checks the log-mean-exp pooling against a naive formula, its gradient, and that the d-epoch equals the b-epoch when every report has one window.

## 5. What is logged per seed and epoch (validation only, January)

Validation pAUC@1e-2 (normalised, area to FPR 0.01 divided by 0.01), AUC, TPR@1e-2, BCE of the report logit, R20 and R100 (share of the validation malware reports still above the validation 1% threshold after 20 / 100 pool calls are prepended; the same fixed draws as `baseline/r1.py` / `inmem_pad.val_robust_set`: `default_rng([8200, row])`, pool = the fold's training pool), the validation 1% threshold, the share of validation benign reports above the threshold among reports with > 8 windows (and <= 8), with the counts, and the training loss. For c also the M3 init: validation metrics of its first-window score (its normal score) and R20 / R100 under that score. Validation logits of every seed and epoch are stored (`.npy`, scores only).

## 6. Pre-registered selection rule

Let ref_f = mean over seeds 0-2 of R1-b (lr 1e-3, epoch 2) on fold f: P_f (validation pAUC@1e-2), R20_f, R100_f. Fold 9: stored runs. Fold 4: R1-b is trained fresh (seeds 0, 1, 2, lr 1e-3, same recipe as the stored runs, using the new code `baseline/r1i.py`). The new code is not re-run on fold 9 for R1-b; a short CPU/GPU smoke test checks that its window building and its max-pooled loss equal `baseline/r1.py` on a small subset.

1. **Collapse guard:** a cell is excluded if any of its seeds has validation AUC < 0.6 at that epoch.
2. **Eligible on fold f:** mean R20 >= R20_f - 0.02 AND mean R100 >= R100_f - 0.02 (absolute differences; the same margin as `r1_select.py`).
3. **Step 1 (fold 9 only):** among cells eligible on fold 9, the top 2 by mean fold-9 validation pAUC@1e-2 (ties: lower validation BCE) go to Step 2. If fewer than 2 are eligible, the eligible ones go; if none is eligible, the result is "no variant improves on R1-b" and Step 2 and 3 are NOT run.
4. **Step 2 (fold 4):** train the configuration(s) of those cells and R1-b (lr 1e-3), seeds 0, 1, 2, 3 epochs (all epochs are logged; only the two pre-registered cells, and the reference at epoch 2, are used for the decision). A cell is eligible overall if it is eligible on BOTH folds.
5. **Choice:** among cells eligible on both folds, the highest mean over the two folds of the validation pAUC@1e-2 (each fold = mean over its 3 seeds).
6. **"Improvement":** only if the chosen cell's mean pAUC exceeds R1-b's (the same ref_f) by >= 0.02 (2 points) on BOTH folds. Otherwise the result is **"no variant improves on R1-b"**, Step 3 is NOT run and the null result is written up.

## 7. Stopping rules

- A collapsed seed (AUC < 0.6) only excludes its cell (rule 1); if every seed of a configuration collapses at epoch 1, the configuration is dropped and the fact recorded.
- Any failed automatic check (split hash, pool disjoint from validation, the first window equals the standard 512-token row, the window count equals the stored token count, determinism of the M3 init when rerun with the same seed on a tiny subset) writes `STOP.txt` and stops that branch.
- **GPU budget (T4; one windowed seed-epoch about 2.4 min, M3 init seed about 4 min): fold 9 about 2 h, fold 4 about 1.2 h, Step 3 (if reached) about 3 h; total estimate 6 h; stop if the job passes 9 h** and report what finished.
- A kernel that stays QUEUED > 60 min follows the queue rule of section 1.
- No cell is added or removed after the first training run; no learning rate other than the stated ones; no extra epochs.

## 8. Step 3 (only if "improvement"; specified now, run later)

Chosen cell, 10 seeds (0-9), trained on all 75,298 January reports (for c the init = the final M3 of the same seed, trained on all January with the final recipe; padding pool = the 21,507 benign fold-9 training reports as R1 and the final M3), weights after the chosen epoch. April is scored ONCE: clean (pAUC@1e-2, TPR@1e-3, TPR@1e-2, AUC, F1 at logit 0, detection at the clean 1% threshold; seen / unseen as `results/groupsplit/r1/seen_unseen/`), the 13 attack sets of `attack_B` incl. the adaptive all-windows padding and the padded-benign FPR, white-box greedy as `baseline/r1_wb.py` (seeds 0-2, 500 reports), cluster-bootstrap contrasts (1,000 resamples, numpy seed 0, groups = hash_apis, resolved only if the interval excludes 0) against M3 and R1-b on every cell. Checks: unedited scores reproduce stored logits where models are shared; no seed with April AUC < 0.6.

## 9. Known weaknesses, written before the results

- **Noise is as large as the effect that has to be found.** R1-b's validation pAUC has an SD of about 0.06 over seeds on fold 9; the mean of 3 seeds has a standard error of about 0.035, while the improvement threshold is 0.02. Choosing the top 2 of 15 cells by that number favours cells that were lucky (winner's curse); the second fold and the requirement of >= 2 points on both folds are the only guard. A cell can pass by chance. I will report seed spreads and the paired (same seed) differences next to every pass.
- **January fold 9 does not show the April clean gap** (Step 0: R1-b above M3 by 12 points of validation pAUC). The rule can improve the January number without improving April. A null result is the more likely honest outcome; a pass would still need Step 3 to mean anything.
- The "> 8 windows" benign false-alarm share rests on 5 benign validation reports on fold 9 (and a similar handful on fold 4); it is logged but cannot support a choice.
- Three seeds, two folds, one tokenizer, one training budget; fold 4's training part is larger (67,831 vs 66,580) and its benign pool differs.
- The M3 in Step 0 is the epoch-study M3 (padding pool without 2,219 held-out benign reports), not the exact final recipe.
- `results/order_tests/README.md` was listed as reading material but does not exist on `nebula-baseline`; nothing in this job depends on it.

## 10. April evaluations in this job

Steps 0, 1, 2: **none** (no April label, token array or logit was read; the call store file that holds the April rows was loaded only for its length, as in R1's selection).
Step 3: **one opening** (2026-11-28 23:50 UTC), for the chosen cell only (d, lr 1e-3, epoch 2, 10 seeds): (a) the 10 clean April logit arrays of the new model (`r1i_eval.py`), evaluated once together with the stored logits of M3 (Stage I) and R1-b (`results/groupsplit/r1/logits_r1.npz`); (b) the attack scores of the new model on the 13 sets (`r1_attack.py --family r1d`; M3 and R1-b re-used from the earlier job's kernels `nebula-r1-m3score`, `nebula-r1-score-a/b`); (c) white-box greedy, seeds 0-2 (`r1_wb.py --family r1d`). choice.json was committed before any April number existed for the new model.

## Deviations (all of them)

1. **Step 1 produced one eligible cell, not two.** The rule says the eligible ones go forward; Step 2 trained d (lr 1e-3) and the reference.
2. **Queue rule used** for the smoke kernels (copies pushed on `manishsinghxdev`, originals finished first, copies deleted) and for `nebula-r1i-f9-b` (copy pushed after 60 minutes, original finished first, copy deleted). The job therefore touched both accounts; it also READ two stored outputs of earlier jobs from `manishsinghxdev` (`nebula-es-a`, `nebula-r1-score-a`). All kernels of the job itself ran on `msingh9365`, except the queued copies that never ran.
3. `epochs_fold4.md` (all epochs of the fold-4 runs, context only) was added after the fact; the decision uses only the pre-registered cells.
4. `--r1d-logits` / `--keep` options were added to `baseline/gs_seen_unseen.py`, and `--family r1d` / `--pool` handling to `baseline/r1_attack.py` and `baseline/r1_wb.py` (defaults unchanged, so the earlier results are unchanged); the kernel code bundle of `baseline/kaggle/build_kernel.py` now also ships `r1i_choice.json`.
5. The M3 white-box arrays were not re-assembled for Step 3; the M3 number quoted in the README comes from the R1 job.
6. Step 0's M3 is the epoch-study M3 (see section 9), as announced.
