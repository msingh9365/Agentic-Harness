# Job J: which kind of malware is it? (8-class family classification) - PRE-REGISTRATION

Written and committed BEFORE any training run of this job (2026-12-16). Branch `claude/project-thread-ab7m0q` (from `main-results`, commit ded5e3d; the session's required branch name replaces `gpu-families` of the brief). Kaggle account: **`msingh9365`** (private kernels, private datasets). Nothing in this job chooses a model or a setting from an April number. Anything that changes later goes under "Deviations" (end of file) with the reason, before the affected numbers are read. Brief: `/mnt/project-files/jobs/jobJ_family_classes.md`; the owner chose the option "add class weights as a second choice" on 2026-12-16.

## 0. Questions
1. **Q1 (main):** trained as 8-class models (benign + 7 malware types), does MC-M3 (attention pooling + balanced padding) name the family better than MC-M1 (flatten head)? Primary metric: April macro-F1.
2. **Q2:** which families are confused with which (confusion matrix), and how much lower is it on April-unseen reports (`hash_apis` not in January)?
3. **Q3:** does M3's padding robustness carry over to the family label (macro-F1 under random 20 / 100 prepended benign calls)?
4. **Q4 (descriptive):** used as a detector (score = logsumexp of the 7 malware logits minus the benign logit), is the 8-class model as good as the binary final M1 / M3?
Floor: LGBM-MC, a LightGBM on API-name counts (C1' features), 8 classes, CPU.

## 1. Data (checked on CPU 2026-12-14 from `results/hier/data/meta.csv`, `results/groupsplit/split.npz`)
- Tokens `bpe50k_fix` (`gs-fix-inputs`: `variants/bpe50k_fix/x_train.npy`, `x_test.npy`, call store `all.npz`, `labels.npz`). Classes = `ym_train` / `ym_test` codes: 0 benign (clean + windows_syswow64), 1 backdoor, 2 coinminer, 3 dropper, 4 keylogger, 5 ransomware, 6 rat, 7 trojan. Counts asserted (January 24,668 / 11,061 / 6,891 / 8,243 / 4,378 / 9,627 / 1,697 / 8,733; April 8,003 / 1,940 / 1,684 / 252 / 1,041 / 2,139 / 1,258 / 1,085).
- Validation = group-split fold 9 (`nebula-groupsplit/split.npz`, hash asserted): training part 66,580, validation 8,718. **Known weakness:** on fold 9 the rat validation reports are ONE `hash_apis`-stricter group (542 reports) and keylogger TWO groups (608; one has 97.7%). Every one of the 10 folds has the same problem, so no fold is better. Validation macro-F1 therefore measures rat and keylogger on 1-2 groups; it is only used for the two choices below.
- Context only (not a baseline of this job): REPORT 5.3, old random split, seed 0, 3-fold, macro-F1 0.67 (BPE).

## 2. Models (fixed; the only free choices are the epoch and the class weights)
- Code path of `baseline/dr_train.py` (Job G), which reproduces the Stage I final models exactly; new driver `baseline/fam_train.py` imports it and changes only: 8 outputs (`numClasses = 8`), cross-entropy loss, the labels `ym`, and the outputs.
- **MC-M1:** `pe.build_chunks(pe_mode="paper", pool_mode="flatten", n_classes=8)`, AdamW lr 2e-3, wd 1e-2, batch 96, clip 0.5, dropout 0.3, one `fit(epochs=1)` per epoch.
- **MC-M3:** the same with `pool_mode="attn"`, lr 1e-3, balanced padding each epoch (`dr_train.edit_rows`: p 0.5, k ~ U{1..50}, prepend / insert 50/50, stream 7000, pool = the 21,507 benign reports of the group-split training part). Padding never changes the label.
- **Class weights** w in {**plain** (none), **balanced**}: balanced = `CrossEntropyLoss(weight=w)` with w_c = N / (8 n_c), n_c = class counts of that run's training rows (sklearn "balanced").
- `C.set_seed(seed)` before the model is built; the padding stream uses the same seed.

## 3. Choice of epoch and class weights (January only, step S)
- Per model, cells = w in {plain, balanced} x epoch 1..5; seeds 0-4; ONE 5-epoch run per (model, w, seed) on the fold-9 training part (constant lr: the state after epoch k is the state of a k-epoch run). After every epoch: validation logits [8,718 x 8] stored, validation macro-F1 (8 classes, argmax), per-class F1 and the unweighted validation cross-entropy. **No April report is scored in step S.**
- **Rule (per model):** collapse guard: a cell with any seed's validation macro-F1 < 0.2 is excluded. best = the cell with the highest mean validation macro-F1 over the 5 seeds; SE = sample std / sqrt(5); every cell with mean >= best - SE is tied. Among tied cells: fewest epochs, then **plain** before balanced, then lower mean unweighted validation cross-entropy.
- `results/families/choice.json` is written by `baseline/fam_select.py` and committed BEFORE any final run is launched. 2 models x 2 w x 5 seeds = 20 runs.

## 4. Final runs and the ONE April opening (step F)
- MC-M1 and MC-M3 at the chosen (w, epoch), **all 75,298 January reports**, seeds 0-9. Each model writes April logits [17,402 x 8] for three sets: clean, `random_20_prepend`, `random_100_prepend` (the Stage J sampler `twolevel_attack.build_set`, EVAL pool = the 3,161 benign validation-slice reports with >= 1 call, cut 512; reports without calls unedited), and its weights. Scores only.
- **LGBM-MC** (CPU, deterministic, one model): C1' features (counts of the 2,856 API names), `LGBMClassifier(objective="multiclass", n_estimators=300, num_leaves=31, learning_rate=0.05, random_state=0)`, plain (no class weights; fixed now), all January; scored on the same three sets (count edits as C1'). A fold-9 copy gives a validation macro-F1 for context only.
- **April opening 38**: all April numbers of this job are computed ONCE by `baseline/fam_eval.py` after all final runs exist.
- **Primary (Q1):** macro-F1 over the 8 classes (argmax), per seed, mean over 10 seeds. Contrast MC-M3 minus MC-M1, paired by seed index. Two bootstraps of the per-seed-mean difference, 1,000 resamples, `numpy.random.default_rng(0)`: (a) stratified by class (reports resampled within class); (b) cluster: cells = (`hash_apis` group, class) resampled within class (`dr_groups.npz`, 2,509 April groups). **Resolved** only if BOTH 95% intervals exclude 0 AND at least 7 of 10 seeds go the same way (EVAL_PROTOCOL 5 rule applied to macro-F1). Otherwise "not resolved".
- **Secondary (descriptive):** per-class recall, precision, F1; confusion matrix (row-normalised, mean over seeds); malware-only macro-F1 (reports of the 7 malware classes, argmax over the 7 malware logits); balanced accuracy; 10-seed ensemble (mean logits); every metric on April, April-seen and April-unseen (`hash_apis` vs all January, as P2 of NOTES 24). LGBM-MC next to both (single model, no seed spread), with LGBM-MC minus MC-M1 / MC-M3 cluster intervals.
- **Q3:** macro-F1 and per-class recall on the two padding sets, MC-M3 minus MC-M1 with the cluster interval and seeds each way.
- **Q4:** pAUC@1e-2 (normalised, on the detection score) and detection at 1% FPR of MC-M1 / MC-M3 next to the stored binary final M1 / M3 April logits (`gs-fix-models`, seeds 0-9); paired 8-class minus binary, cluster interval; descriptive.
- **Written expectation (before any result):** rat and keylogger are the worst classes; dropper / trojan / backdoor are mixed up with each other; April-unseen is much lower than April-seen; MC-M3 vs MC-M1 on clean macro-F1 is open; MC-M3 keeps more macro-F1 under 20 prepended calls; balanced weights help the small classes on recall and cost precision.

## 5. Checks (a failed check writes `results/families/STOP.txt`)
Split hash; class counts; benign pool 21,507; no April row in any training set (step S and F train on January rows only, asserted); labels 0-7; step S never calls the April scorer (asserted: the S path has no access to `x_test`); unedited set 0 equals the clean logits of the same model; LGBM-MC feature matrix 2,856 columns; collapse guard on April (any seed macro-F1 < 0.2 or detection AUC < 0.6 -> STOP before any table is written).

## 6. Budget
Step S: 20 runs x 5 epochs on 66,580 reports, M1 about 0.6 min/epoch, M3 about 1.1 min/epoch (Stage B: 371 s for 6 epochs) = about 1.5 GPU-h. Step F: 20 runs at the chosen epochs + 3 sets x 17,402 scoring = about 1.0-1.7 GPU-h. **Estimate about 3 GPU-h; stop and report above 4.5 GPU-h.** Kernels on T4 x2 (one worker per GPU).

## 7. Deliverables
`results/families/README.md` in plain English, `STATUS.md` (kernels, accounts, GPU time, deviations), `selection_tables.md`, `choice.json`, `tables.md`, `fig_confusion.png`, `checks.json`, `results.json`. April opening recorded in the root NOTES list. Push the branch; do not merge into `main-results`.

## Deviations
(1) Branch name as stated at the top. (2) Step F kernel version 1 lacked the choice file and produced no runs; version 2 is the run used (STATUS). No design change.
