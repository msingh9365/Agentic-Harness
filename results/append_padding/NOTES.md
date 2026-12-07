# NOTES: Job F, append-inclusive balanced padding (M3-A, R1d-A) and overlapping windows (R1d-AO): PRE-REGISTRATION

Written and committed BEFORE the first training run of this job. Branch `gpu-append-padding` (from `main-results` = `gpu-timeline-model` + `rope-test` + `dilution-attack`, de3e26b; no merge conflicts). Everything below is fixed. Anything that changes later is written under **Deviations** at the end, with the reason, before the part it concerns is read.

## 0. Question, in plain words

Job E showed that harmless calls added at the END of a report hurt every model we have: M3 79.0 -> 67.9 %, R1-d 77.7 -> 54-59 %, R1-b -> 54 %, M4 -> 4-14 % (detection at the clean 1 % threshold). Our balanced padding has only ever put calls in FRONT or INSIDE a report, so the models never saw an appended call in training. The first window of a long report is changed by an append only a little, but the last, partly filled window is mostly padding calls, and the windowed models then mix that window in. Two fixes are tested:

1. **Train with append too.** The padding position is prepend / insert / append, 1/3 each (cells M3-A and R1d-A).
2. **Overlapping windows for R1-d** (512 tokens, a new window every 256 tokens, cell R1d-AO), so that no window is mostly a mix of the end of the report and a lot of padding by accident, and the mean over windows has twice as many windows to average.

Questions: does training with append close the append weakness? What does it cost on clean data and on prepending? Do overlapping windows help?

## 1. Hard rules

- Kaggle tokens are never printed, logged or committed. Datasets and kernels are private. **One Kaggle account per job: `msingh9365`** for the whole job (recorded in `STATUS.md`). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other is deleted; both recorded in STATUS.md.
- Padded (edited) reports exist only in memory. Scores are saved, never edited reports or their tokens.
- **No April number is used for any choice.** Steps 1-2 (selection) compute no April number and open no April label, token array or logit (the call store file with the April rows is loaded only for its length, as in the earlier selection jobs). April is scored once, in Step 3, only for the chosen cells.
- No malware is run or modified. The authors' package is changed only through `patches/`. A failed check writes `STOP.txt` (reason) in `results/append_padding/` and stops that branch of work.
- Everything is committed before the first training run (this file), and `choice.json` is committed before any April number of the new cells exists.

## 2. Cells (all: balanced padding p 0.5, k ~ U{1..50} calls, calls drawn from the benign pool as today, corrected tokenizer `bpe50k_fix`)

Common recipe (as the final M3 and R1-d): model `pe.build_chunks(pe_mode="paper", pool_mode="attn")` (50,001-row embedding), AdamW weight decay 1e-2, gradient clip 0.5, dropout 0.3, **lr 1e-3** (constant), batch 96 reports (micro-batches of 24, halved on CUDA out-of-memory), padding applied to the call list of the whole report BEFORE cutting into windows, padding pool = the benign reports with at least one call of the fold's TRAINING part (fold 9: 21,507, asserted; for the final models the pool stays the fold-9 training benign reports, as the final M3 and R1-d).

| cell | pooling over the windows of the padded report | windows | padding position (1/3 each) | epochs evaluated |
|---|---|---|---|---|
| **M3-A** | attention pooling inside the model; the report score is the logit of the FIRST 512 tokens only (the authors' trainer, as the final M3) | first 512 tokens | prepend / insert / append | 1, 2, 3 |
| **R1d-A** | log-mean-exp over all windows, tau = 1: `lme = log(sum_j exp z_j) - log n_w` (as R1-d; BCE on that logit) | stride 512, last window zero-padded, at most 64 (cap 32,768 tokens) | prepend / insert / append | 1, 2, 3 |
| **R1d-AO** | as R1d-A | **stride 256**, window j = tokens [256 j, 256 j + 512), last window zero-padded; number of windows `1` if T <= 512 else `ceil((T - 512)/256) + 1`, with T = min(total tokens, 32,768) (cap 32,768 tokens unchanged, so at most 127 windows) | prepend / insert / append | 1, 2, 3 |
| **References** | **M3** (`m3:ref`: balanced padding as before, prepend / insert 50/50, stream 7000, first 512 tokens, the 3-epoch recipe) and **R1-d** (`d:ref`: stride 512, stream 7000, lr 1e-3) | as the final models | prepend / insert 50/50 | 1, 2, 3 (the reference value is taken at the epoch of the final recipe: **M3 epoch 3, R1-d epoch 2**) |

`log n_w` uses the number of windows actually present in the report (the overlapping count for R1d-AO).

**Append definition** (training and tests): the k added calls go after the LAST API call of the report and before the tail piece (`callstore.build_fast` with `gaps = [n_calls] * k`; the same position as `dil_sets.py` / `dilution.py`). A report without calls is never edited (as the earlier plans).

**Padding plan of the new cells** (`baseline/make_pad.plan_train_row_append`, new, tested): `numpy.default_rng([7500, seed, epoch, row])`; draw 1 `random() < 0.5` -> edited (else not; reports without calls never); draw 2 `integers(3)` -> 0 prepend, 1 insert, 2 append; draw 3 `integers(1, 51)` = k; then k times (uniform pool report, uniform call of it); insert: sorted `integers(0, n_calls + 1, k)` gaps; append: gaps all n_calls. **A new stream (7500)** is used so that the three-way choice does not reuse the numbers of stream 7000; the reference cells keep stream 7000 and the old `plan_train_row` unchanged. The batch-order stream is that of the references (`[9300, seed, epoch]`). The same seed gives the same initial weights in a cell and in its reference (paired).

## 3. Folds, seeds, validation sets (January only)

Folds 9 (66,580 train / 8,718 validation; `results/groupsplit/split.npz`) and 4 (67,831 / 7,467; epoch-study fold 4), split hash asserted; seeds **0, 1, 2**; epochs 1, 2, 3 (one 3-epoch run per cell, fold and seed; validation after each epoch). Every cell and its reference are trained **in this job** with the same code, folds and seeds. Reason: the stored reference runs (`results/groupsplit/r1_improve/runs_fold9|fold4`, the M3 init of cell c, `results/timeline_model/runs_fold4/r0`) contain no weights, so they cannot be scored on the new validation sets A200, A1000 and IL. All reference numbers used in the selection come from this job's retrained references. The stored clean / R20 / R100 numbers of the earlier runs are compared with the retrained ones as a reproducibility check (reported, not binding; GPU runs are not bit-identical) in `selection_fold*.md`.

**Validation sets** (each validation report of the fold; fixed now; same draws for every cell; malware and benign reports are edited alike; reports without calls stay unedited in A and IL; pool = the benign reports with >= 1 call of the fold's TRAINING part, the pool of the training):

| set | edit | draws |
|---|---|---|
| clean | none | |
| R20, R100 | 20 / 100 random pool calls PREPENDED | `default_rng([8200, row])`, per call uniform pool report, then uniform call (the draws of the stored R20 / R100; malware numbers are comparable to the earlier jobs) |
| A200, A1000 | 200 / 1,000 random pool calls APPENDED (after the last call, before the tail piece) | `default_rng([8300, row])`: 1,000 draws (`pool index = integers(0, |pool|, 1000)`, `call = integers(0, n_calls of that report)`); A200 uses the first 200 (nested, as the Job E append sets) |
| IL | interleave as Job E: blocks of 100 random pool calls inserted at the first call boundary at or after the start of every ORIGINAL 512-window j = 1 .. w0 - 1 and one block after the last call (w0 = ceil(tokens / 512) of the unedited report, capped at 64; w0 blocks, 100 w0 calls) | `default_rng([8400, row])`: one draw of 100 w0 calls, block b = calls [100 b, 100 b + 100) |

Score of a set = **detection**: share of validation MALWARE reports above the validation clean 1 % threshold (`padtest.thresholds(clean validation logits, labels, 0.01)`; strictly above); and **padded-benign FPR**: share of the validation BENIGN reports above the same threshold after the same edit. Both are logged for clean, R20, R100, A200, A1000, IL. The windows of a validation report of a windowed cell are those of the cell (stride 512 or 256, cap 32,768 tokens); the report logit is the cell's pooling (M3-A: first window only). Per epoch also: validation pAUC@1e-2 (normalised), AUC, TPR@1e-2, BCE, the threshold and the training loss. Validation logits of every set (`.npz`) are stored (scores only).

Automatic checks per process (STOP.txt on failure): split hash; pool disjoint from validation; the first window of 500 random validation reports equals the standard 512-token row; the window counts of the new windowing are the formula of section 2 on 500 random reports and on edited ones; the edited token total = original + added tokens and the first tokens equal `callstore.build_tokens` on 200 reports of every new set; the new plan with append mapped to prepend/insert-free cases never changes the number of calls of a report other than adding k; R20 / R100 malware draws equal `r1.val_robust_windows` on a sample.

## 4. Selection rule (written before any training)

Cells = cell x epoch, 3 seeds each; reference of a cell = its family reference at the reference epoch (M3: epoch 3; R1-d: epoch 2), mean over the same 3 seeds, per fold: P_f (clean validation pAUC@1e-2), R20_f, R100_f.

0. **Collapse guard:** a cell is excluded if any seed has validation AUC < 0.6 at that epoch on either fold.
1. A cell (family M3-A vs M3; R1d-A and R1d-AO vs R1-d; epochs 1, 2, 3 each) is **eligible** if, on BOTH folds, (i) mean clean validation pAUC@1e-2 >= P_f - 0.02, (ii) mean R20 >= R20_f - 0.02 and mean R100 >= R100_f - 0.02, (iii) mean padded-benign FPR on A1000 <= 2 % (absolute; the reference's value is printed next to it).
2. Among the eligible epochs of a family the choice is the **highest mean A1000 detection over the two folds** (each fold = mean over its 3 seeds); ties: higher mean clean pAUC, then lower epoch.
3. **R1d-A versus R1d-AO:** the one whose chosen epoch has the higher mean A1000 detection goes to Step 3. **The other goes too if it is also eligible and the GPU budget allows** (section 6: it goes if the hours used so far plus the estimate for its Step 3 stay within the cap; the estimate is written to STATUS.md before the decision). The "overlap helps" claim needs both, so a skipped cell leaves that claim "not tested".
4. A family with no eligible epoch: reported (the nearest cell and why it fails), its Step 3 is skipped, the other families continue.
5. Selection files: `selection_fold9.md`, `selection_fold4.md` (all cells, all numbers, seed spreads, paired differences to the reference), `choice.json` (committed before any April number). No cell is added or removed after the first training run; no other learning rate, epochs, tau or window setting.

## 5. Step 3, final models and April (only the chosen cells; specified now)

- **Training:** chosen cell, **10 seeds (0-9)**, all 75,298 January reports, number of epochs = the chosen epoch (same streams as in the selection run), padding pool = the 21,507 fold-9 training benign reports; weights and the April report logits after the last epoch are stored (logits as scores only; the weights are kept in the kernel output for the scoring step). The references are the existing final models (M3: `gs-fix-models/m3`, R1-d: `gs-r1i-w/r1d`, 10 seeds each) with their stored April logits and stored attack scores; (model, set) pairs that were never scored before (see below: natural-order sets for R1-d) are scored from the stored weights with the same code.
- **April, scored ONCE** (every set below for every chosen cell; all are fixed here): 
  - clean: pAUC@1e-2, TPR@1e-3, TPR@1e-2, AUC, F1 at logit 0, detection at the clean 1 % threshold; seen / unseen sequences as `baseline/gs_seen_unseen.py`.
  - earlier attack sets (`attacks_prepend_insert.md`): random 20 / 50 / 100 prepend, random 200 insert (the sets of `r1_attack.py` / `abl_attack.py`), LightGBM 50 prepend, natural-order 50 prepend and insert (`make_pad.plan_test_row_natural`), the adaptive all-window padding `adaptive_50_every_window` (windowed cells and R1-d only), white-box prepend greedy (500 malware reports, 50 steps, seeds 0-2; `gs_attack --mode wb` for M3-A, `r1_wb.py` for the windowed cells).
  - Job E sets (`attacks_append.md`): append random and natural N = 200, 500, 1,000, 2,000, 4,000; interleave random / natural; 100 in front + 1,000 behind (random / natural) (`dilution.py`, 15 sets with the unedited one); window-level greedy append (500 malware reports, 32 steps, seeds 0-2; `dil_wb.py`, windowed cells; references' stored results from `results/dilution`).
  - padded-benign FPR for every set (April benign after the same edit, at the model-seed's clean 1 % threshold).
  - For R1d-AO the code is the same scorer with stride 256 (new `--stride` switch, default 512 = the old behaviour).
- **Bootstrap contrasts** (`contrasts.md`): 1,000 resamples, numpy seed 0, cells = (hash_apis group, class), resampled within class, one resample shared by all models, seeds and sets, **thresholds recomputed per resample** (as `dil_eval.py`), value = mean over seeds, interval = 2.5 / 97.5 percentiles. Pairs: M3-A - M3, R1d-A - R1-d, R1d-AO - R1-d, R1d-AO - R1d-A, and each new cell - M3. On every set (detection, FPR) and on clean pAUC@1e-2. **"Resolved" only if the cluster interval excludes 0.**
- **Checks** (`checks_*.json`): stored scores of the references: the unedited row of every stored score file equals the stored April logits (limit 1e-4; the tolerance of the earlier files, 2e-3, is reported if the older file needs it); new cells: unedited scores equal their own stored April logits (1e-4); edited token totals = original + added; window counts as defined in section 2 (ceil formula, caps); no seed with April AUC < 0.6 (STOP otherwise).

## 6. Claim rule (written before any result)

- **"Append weakness fixed"** for a cell (against its reference: M3-A vs M3, R1d-A vs R1-d, R1d-AO vs R1-d) only if ALL of: (a) detection on append-1,000 random (`app_rnd_1000`) is resolved HIGHER (interval above 0); (b) clean pAUC@1e-2 is NOT resolved lower (the interval does not lie entirely below 0); (c) detection on random-100 prepend is NOT resolved lower by more than 5 points (the upper end of the interval is not below -5 points); (d) the padded-benign FPR of the cell under append-1,000 random stays <= 2 % (mean over seeds). Otherwise the claim is **"no difference shown"** (a not resolved) or **"worse"** (a resolved lower, or a (b)/(c)/(d) failure), as the intervals say.
- **"Overlap helps"** only if R1d-AO - R1d-A is resolved POSITIVE on both `app_rnd_1000` and `app_nat_1000` (and the other append sets are reported) AND clean pAUC@1e-2 shows no resolved loss. Otherwise "no difference shown" or "worse".
- Every claim is also given with the seed-level counts (seeds above / below the reference) and states which sets are known to be near the noise floor.

## 7. Budget and stopping rules

Measured earlier on a T4: a windowed seed-epoch about 2.4 min, an M3 seed (3 epochs) about 4 min, windowed scoring about 7 min per seed for 15 April sets (Job E: 72 min per 10 seeds). Overlapping windows double the windows. **Estimate (GPU-hours, T4):** Step 1-2: 6 (fold, seed) pairs x (M3 + M3-A + R1-d + R1d-A + R1d-AO, 3 epochs, training plus the 6 validation sets) about 1.1 h = about 7 h (about 3.5 h wall on two GPUs). Step 3: training 10 seeds of up to 3 cells about 5 h, April scoring of 3 cells (earlier sets, Job E sets, natural sets for R1-d) about 6 h, greedy attacks about 2 h = about 13 h. **Cap of the whole job: 30 GPU-hours; stop and report what finished if the job passes it.** A kernel QUEUED > 60 min follows the queue rule (section 1). If the first selection kernel shows the estimate above is more than 1.5 times too low, STATUS.md says so and the cap is applied to the new estimate before the decision in section 4 point 3.

## 8. Known weaknesses, written before the results

- Three seeds and two January folds; the selection noise (seed SD of validation pAUC is about 0.06 in the earlier jobs) is larger than the 0.02 margin, so a cell can pass or fail by chance. Winner's curse applies to the epoch choice.
- January validation does NOT reproduce every April effect: in earlier jobs January fold 9 had R1-b above M3 in pAUC, the opposite of April. A1000 detection on January is a proxy for the April append sets, not a replacement. Padded-benign FPR on validation rests on about 3,161 (fold 9) / 3,000 benign reports, so the 2 % rule resolves about 0.5 points only.
- The validation sets A200 / A1000 / IL use random calls only (no natural-order runs); the natural sets are tested on April only after the choice.
- The padding stream of the new cells (7500) is not the stream of the references (7000); the reports edited in an epoch are not the same reports. A part of any difference can come from different draws (seeds paired for initial weights only).
- M3 is trained with append positions that change at most its first 512 tokens for short reports only; most of M3-A's training signal for append is therefore indirect or absent for long reports. The result for M3-A may well be "no difference shown".
- Overlapping windows double the training windows and change the effective weight of long reports in the loss. R1d-AO is not tuned (same lr, tau, epochs grid as R1d-A).
- The references are retrained here instead of re-using stored runs (section 3); their numbers differ from the stored ones by the usual GPU run-to-run noise.

## 9. April evaluations in this job (pre-registered list)

Steps 1-2: **none**. Step 3: **one opening** for the chosen cells: (a) 10 clean April logit arrays per chosen cell (`ap_eval_clean`), evaluated once together with the stored logits of M3 and R1-d; (b) attack scores of the chosen cells on the earlier sets and the Job E sets (and the natural-order sets for R1-d from its stored weights); (c) white-box prepend greedy and window-level greedy append, seeds 0-2. The date and time of the opening is written in STATUS.md and in the Deviations if anything is scored a second time. No other April number is computed.

## Deviations (all of them)

Written before any April number of this job exists (no April number has been computed yet; selection is still running).

1. **Adaptive all-window padding for the stride-256 cell.** The set `adaptive_50_every_window` (50 pool calls at the first call boundary at or after the start of EVERY window of the stride-512 layout, at most 64 windows, `r1_attack.adaptive_sequence`) is scored for every windowed cell, so R1d-A, R1d-AO and R1-d have the same edited reports. For R1d-AO the attacker also knows the window layout of the model, so a second set `adaptive_50_every_window_s256` puts 50 calls at the start of every 256-token window (at most 127 windows, the same draws `default_rng([6100, row, window])`); this set is scored for R1d-AO only and is reported next to the first. Because 50 pool calls are longer than 256 tokens, this set pushes almost every report to the 127-window cap; it is a very strong attack on that layout by construction, not a like-for-like comparison with the 512 layout.
2. **Where the references' stored scores come from** (named here so that the comparison is reproducible): M3 clean logits `results/groupsplit/stage_fgh/stage_i/logits_fixed_models.npz` (`f3_test`); M3 earlier attack sets `results/groupsplit/ablations/scores/scores_m3.npz` (includes the natural-order sets); M3 white-box prepend `results/rope_test/attack/wb_m3_seed0-2.npz` (the final M3, 3 seeds; no new M3 white-box run); M3 Job E sets `results/dilution/scores_m3.npz`; R1-d clean logits `results/groupsplit/r1_improve/logits_r1d.npz`, earlier sets `results/groupsplit/r1_improve/scores/scores_r1d.npz`, white-box prepend `results/groupsplit/r1_improve/scores/wb_r1d_seed0-2.npz`, Job E sets and window-level append greedy `results/dilution/scores_r1d.npz`, `wb_r1d_seed0-2.npz`. The natural-order 50 prepend / insert sets of R1-d were never scored before; they are scored in this job from the stored weights (`gs-r1i-w/r1d`) with the same code (`baseline/ap_attack.py --family r1d`), together with an unedited row that must equal the stored April logits (limit 1e-4).
3. **Code of the final step.** `baseline/ap_attack.py`, `ap_dilscore.py`, `ap_wb.py`, `ap_wb_append.py` (a stride-aware copy of `dil_wb.py`; the incremental score of the greedy is checked against full scoring, max difference 3.6e-9 on a smoke model) and `ap_eval.py` are new; the old scripts are unchanged. Window-level greedy append for stride 256: windows that cannot change any more = windows that end inside the prefix, `floor((A - 512)/256) + 1` for a prefix of A >= 512 tokens.
4. **Evaluation reading of "unedited scores of the reference models reproduce the stored April logits".** The reference models are not rescored (their stored scores are used); the check is that the unedited row of every stored score file equals the stored April logits (limit 1e-4 for new files; the older files are accepted within 2e-3, the tolerance they were written with, and the actual maximum is reported in `checks_eval.json`).

## Outcome note (added after selection, no April number exists)

Selection (validation only) gave "none eligible" for all three new cells, so the final step was skipped as pre-registered in section 4. The claims "Append weakness fixed" and "Overlap helps" are "not tested". No rule was changed after seeing results. See `README.md`, `selection_fold9.md`, `selection_fold4.md`, `choice.json`.
