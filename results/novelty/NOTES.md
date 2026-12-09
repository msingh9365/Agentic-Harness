# Job H: an "unfamiliar report" alarm for malware families the model never saw - PRE-REGISTRATION

Written and committed BEFORE any training or scoring run of this job. Branch `gpu-novelty` (from `gpu-drift`, commit fee5a93; Job G is not merged yet). Kaggle account: **`msingh9365`** (private kernels, private datasets). Brief: `jobs/jobH_unfamiliar_alarm.md` (project files). Nothing in this job chooses a model, a layer, a distance, k or any other setting from an April number; every setting below is fixed now. Anything that changes later goes under "Deviations" (end of file) with the reason, before the affected numbers are read.

## 0. Questions
1. Does a novelty score on the model's internal vector separate a held-out (never seen) malware family from the April benign reports?
2. If half of the 1% false-alarm budget is spent on novelty flags, is more of the unseen family caught than by the malware score alone at the same total budget?
3. Is this better for M3 than for M1?

## 1. Models (same recipes and code path as Job G, `results/drift/NOTES.md` sections 1-2)
- **LOFO models:** retrained exactly as Job G Part 1 with `baseline/dr_train.py` (functions `setup`, `train`, `predict`, `build_model` are imported unchanged): 7 families (1 backdoor, 2 coinminer, 3 dropper, 4 keylogger, 5 ransomware, 6 rat, 7 trojan) x M1 and M3 x seeds 0, 1, 2 = 42 runs. Training rows = all January except the malware of family f (asserted per run: 0 reports of f, benign 24,668, row count 75,298 - January count of f). M1 = flatten head, lr 2e-3, 1 epoch; M3 = attention pooling + balanced padding (p 0.5, stream 7000, pool 21,507 benign group-split training reports), lr 1e-3, 3 epochs. **Weights are saved this time** (kernel output `weights/<model>_f<f>_s<seed>.pt`).
- **Check H1:** each retrained model's April logits must equal Job G's stored logits (`results/drift/scores_lofo.npz`, key `<model>_f<f>_s<seed>`) with max |difference| <= 1e-4. Checked after download, before any novelty number is read. A model failing H1 is written in STATUS.md and used anyway; the README says so.
- **Reference models:** the final M1 and M3 (all of January), seeds 0, 1, 2, weights `gs-fix-models/m1|m3/seed{0,1,2}.pt`, no retraining. Their recomputed April logits are compared with the stored ones (`seed<k>_april.npy`; recorded; tolerance 1e-4 as H1, same consequence).

## 2. The internal vector h(x) and the novelty scores (fixed now)
- **h(x)** = the INPUT of the model's last linear layer, i.e. of `model.classifier_head[-1]` (`nn.Linear(64, 1)`, the layer that outputs the logit), captured with a forward pre-hook, in eval mode (dropout off), on the standard first-512-token row of the report (`x_train` / `x_test` of `bpe50k_fix`, no padding edit). In the authors' class the head is `Sequential(Sequential(Linear(d_in, 64), ReLU, Dropout(0.3)), Linear(64, 1))`, so for **both M1 (d_in = 512 x 64 flatten) and M3 (d_in = 64, attention pooling) h is the 64-value vector after the ReLU of the hidden head layer**. Size 64 asserted. The logit returned by the same forward pass is asserted equal to `dr_train.predict` (batch 512).
- **Normalisation:** h / max(||h||, 1e-12) (`torch.nn.functional.normalize`); norms of non-zero vectors asserted within 1e-4 of 1. A vector that is exactly zero (all ReLU units off) stays zero; the number of such reports is recorded (cosine similarity 0 to everything, so it gets kNN distance 1).
- **Reference set R** of a model = the embeddings of ALL of that model's own January training reports: LOFO model = January minus the malware of family f (asserted: no report of f in R; size = training rows); final model = all 75,298.
- **N1, kNN distance:** mean cosine distance (1 - cosine similarity of the normalised vectors) to the k = 10 nearest neighbours in R; exact search, float32 matmul on GPU in blocks of 2,048 April reports. April reports are not in R, so no self-match exists (asserted by construction: R is built from January rows only).
- **N2, Mahalanobis:** on the normalised vectors of R, class means mu_benign and mu_malware, ONE shared covariance S = (1 / |R|) * sum over both classes of (h - mu_class)(h - mu_class)^T (the pooled within-class covariance, maximum-likelihood form) + 1e-6 x identity, float64; N2(x) = min over the two classes of sqrt((h - mu_c)^T S^-1 (h - mu_c)).
- **N0, control:** -|logit| (near the decision boundary = uncertain).
- Higher = more unfamiliar for all three. No other k, layer, distance or normalisation is added after the first run.
- The kernel stores per model: April logits, N0, N1, N2 (float32) and the normalised April embeddings (float16). No January score is used for any choice.

## 3. Evaluation (April opening 37; once per model; `baseline/nv_eval.py`, CPU)
Thresholds follow every earlier April table: computed on the April benign reports (all 8,003 benign of the 17,402 April reports). **Threshold rule** (`padtest.thresholds`): t_q = the benign score at rank floor(q x 8,003) in descending order, a report is flagged if its score is ABOVE t_q (so at most floor(q n) benign are flagged; at q = 1% this is exactly the detection of `common.roc_summary`, asserted).
For each LOFO model (held-out family f), each novelty score N in {N0, N1, N2}:
1. **Separation:** AUC and normalised pAUC@1e-2 of N for family-f April malware vs all April benign.
2. **Novelty-flag rate:** share of family-f malware with N above its 1% threshold.
3. **Combined alarm (main number):** flagged if logit > t_0.5%(logit) OR N > t_0.5%(N), both thresholds on April benign. Reported: (a) the actual benign flag rate of the combined alarm, (b) detection of family-f malware. Compared with the logit alone at 1% FPR (recomputed from the retrained logits).
4. **Side effects:** detection of the OTHER families' April malware (all April malware not of family f) under the combined alarm vs the logit alone at 1%.
**Reference final models (seeds 0-2):** the same numbers with "family f" replaced by **April-unseen malware** (hash_apis not in the January set, as `b1_split.py`/NOTES 27.3) and, separately, **April-seen malware**; thresholds still on all April benign; plus the benign flag rate of the combined alarm on unseen and on seen benign.
**Contrasts** (cluster bootstrap over `hash_apis` groups: cells = (group, class) resampled with replacement within class, 1,000 resamples, `numpy.random.default_rng(0)`, ALL thresholds recomputed on the resampled benign per draw; ONE resample of the whole April set per draw serves every family and model; value = mean over the 3 seeds (paired by seed index), plus the number of seeds going each way on the point estimate; 95% percentile interval; **resolved only if it excludes 0**):
- **C1 (main claim):** combined(N1) minus logit-alone at 1%, family-f detection, per model (M1, M3), per family and the unweighted mean over the 7 families.
- C2: the same for N2 (and, descriptive, for N0).
- C3: separation AUC, N1 minus N0 and N2 minus N0, per model, per family and mean of 7.
- C4: M3 minus M1 on C1 (and on C2), per family and mean of 7.
- Side effects: combined minus alone, other-family detection, mean over the 7 LOFO models.
- Reference models: combined minus alone on April-unseen and April-seen malware detection, per model.
**Written expectation (before any result):** N1 and N2 separate the held-out family from benign better than N0. Keylogger (far from January in NOTES 22.6) gains the most. Whether the combined alarm beats the score alone on average is open, because the novelty half of the budget also catches new benign software.

## 4. Checks (`checks_novelty.json`; a failed check writes `results/novelty/STOP.txt` and stops that part)
H1 (as above; failure = recorded, not a stop, per the brief); every run json: 0 reports of f in training and in R, benign 24,668, R size = training rows; embedding size 64, norms 1 (or exactly 0, counted); logits of the embedding pass = `predict` logits; arrays finite with shape (17,402,); thresholds at 0.5% and 1% computed only on April benign (by construction in `nv_eval`, asserted: the flag rate of logit-alone on April benign <= 1%); self-match exclusion not needed (no April report in R); **no model with April AUC (logits, all 17,402 reports) < 0.6 (STOP otherwise)**.

## 5. Kernels, accounts, budget
Account `msingh9365`; datasets `msingh9365/gs-fix-inputs`, `nebula-groupsplit`, `gs-fix-models` (private). Two kernels `nebula-nv-a` and `nebula-nv-b`, GPU T4 x2 each (one worker per GPU), the 42 LOFO runs + 6 reference scorings split between them by expected cost. Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded in STATUS.md. GPU estimate and stop rule in STATUS.md before launch. Branch `gpu-novelty` is pushed at the end; not merged (the owner merges).

## 6. April openings (NOTES list; numbering continues NOTES 31)
**37 = H1** (the 42 retrained LOFO models and the 6 final models: April logits, novelty scores and embeddings, once per model). The logits of the LOFO models are the same as opening 35 if H1 holds.

## 7. Files
Code: `baseline/nv_train.py` (kernel driver: training via `dr_train`, embeddings, novelty scores), `baseline/nv_eval.py` (checks, tables, bootstrap, figure). Output: `README.md`, `STATUS.md`, `novelty_tables.md`, `results.json`, `fig_detection.png`, `checks_novelty.json`, `scores_novelty.npz` (April logits and novelty scores only), `runs/` (per-run json), `logs/`.

## Deviations
(none yet)
