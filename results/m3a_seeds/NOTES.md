# NOTES: Job I, M3-A confirmation with 10 fresh seeds: PRE-REGISTRATION

Written and committed BEFORE the first training run of this job. Branch `gpu-m3a-seeds` from `main-results` (f247c11, Job F). Everything below is fixed. Anything that changes later goes under **Deviations** at the end, with the reason, before the numbers it concerns are read.

## 0. Question, in plain words

In Job F (`results/append_padding/`), M3-A (M3 trained with balanced padding that can also go at the END of a report: prepend / insert / append, 1/3 each) at epoch 3 failed the January gate by only 0.3 points: random-20-prepend detection on fold 9 was 45.4 % against a limit of 45.7 %. All other gate conditions passed on both folds, and it caught 13 points more malware under 1,000 appended calls on fold 9. Three seeds were used, and the seed spread is bigger than the 2-point margin of the gate. This job asks one question: **with 10 new seeds, does M3-A at epoch 3 pass the same gate?** If it does, it goes to the April step of Job F, unchanged; if not, the job stops and April is not opened.

## 1. Hard rules (as every job)

- Kaggle tokens are never printed, logged or committed. Datasets and kernels are private. **One Kaggle account for this job: `msingh9365`** (recorded in `STATUS.md`). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded.
- Padded (edited) reports exist only in memory; only scores are saved. No malware is run or modified. The authors' package changes only through `patches/`.
- **No April number is used for any choice.** The gate step opens no April label, token array or logit. April is scored once, only if the gate is passed.
- A failed check writes `results/m3a_seeds/STOP.txt` with the reason and stops.

## 2. What is fixed (no choice is left)

- **Cell:** M3-A exactly as Job F (`baseline/ap_train.py` cell `m3A`: attention pooling, first 512 tokens, balanced padding p 0.5, k ~ U{1..50}, prepend / insert / append 1/3 each, stream 7500, lr 1e-3, AdamW wd 1e-2, clip 0.5, dropout 0.3, batch 96, pool = fold training benign reports with >= 1 call).
- **Reference:** M3 (`m3ref`, prepend / insert 50/50, stream 7000), retrained in this job with the same seeds, paired by seed.
- **Epoch: 3 only.** Epoch 3 is the only M3-A epoch that came near the gate in Job F, so it is fixed now. The runs train 3 epochs and log epochs 1 and 2 as in Job F, but **epochs 1 and 2 play no role in the gate or in any choice.** The reference epoch of M3 stays 3.
- **Seeds: 3, 4, ..., 12 (ten NEW seeds).** Seeds 0-2 already decided that this job exists, so they are not reused for the gate; the gate rests only on data that did not motivate it. A pooled 13-seed view (Job F seeds 0-2 + these 10) is reported as context only and decides nothing.
- **Folds:** January folds 9 and 4, the same split files (hashes asserted) and the same validation sets (clean, R20, R100, A200, A1000, IL; `baseline/ap_sets.py`) as Job F.
- Code: `baseline/ap_train.py` unchanged (`--units m3ref,m3A --seeds 3 ... 12 --epochs 3`). New: `baseline/m3a_gate.py` (the gate, CPU, January only) with a unit test.

## 3. Gate (the rule of Job F, NOTES section 4, unchanged; only the seeds differ)

Means over the 10 seeds, M3-A epoch 3 against M3 epoch 3, per fold:

0. **Collapse guard:** fail if any seed of M3-A has validation AUC < 0.6 on either fold.
1. **Pass** only if on BOTH folds: (i) mean clean validation pAUC@1e-2 >= M3 mean - 0.02; (ii) mean R20 detection >= M3 mean - 0.02 and mean R100 detection >= M3 mean - 0.02; (iii) mean padded-benign FPR on A1000 <= 2 % (absolute).
2. The margins are NOT changed, and no condition is dropped or added, whatever the result.

Also reported (context, decides nothing): paired difference M3-A minus M3 per seed, mean with a 95 % t interval over the 10 seeds, and how many seeds are above / below, for pAUC, R20, R100, A200, A1000, IL; the 13-seed pooled means; the seed SD of each metric.

Outputs: `gate_fold9.md`, `gate_fold4.md`, `gate.json`; if passed also `choice.json` with `final_cells = [{"cell": "m3A", "epoch": 3}]` (copied to `baseline/ap_choice.json` for the kernel). Both are committed before any April number exists.

## 4. If the gate is passed: the April step

Exactly Job F NOTES sections 5, 6 and 9 for M3-A only (the R1-d cells are not part of this job): `baseline/ap_final.py --cell m3A --epochs 3`: 10 seeds (0-9) on all 75,298 January reports, padding pool the 21,507 fold-9 training benign reports; April clean logits; the earlier attack sets, the Job E append / interleave sets, white-box prepend greedy (seeds 0-2); `baseline/ap_eval.py` against the stored final M3 (clean logits, attack scores, Job E scores, white-box). Cluster bootstrap and the claim rule **"Append weakness fixed"** of Job F section 6 (a)-(d), unchanged. **One April opening**, its date written in STATUS.md and in the NOTES list of April openings.

If the gate is failed: the job stops, April is not opened, the claim stays "not tested", and the README says so with the numbers.

## 5. Written expectation (before any result)

The Job F gap was 0.3 points on one condition with 3 seeds; with 10 seeds it is about equally likely to pass or fail. The R20 difference on fold 9 is the condition to watch. If it passes, I expect M3-A to catch clearly more malware under append-1,000 on April and to lose little on clean data; whether that is resolved by the cluster bootstrap is open.

## 6. Budget

Measured in Job F on a T4: one (fold, seed) unit of M3 + M3-A with validation sets is about 9 min. Gate step: 2 folds x 10 seeds = 20 units, about **3 GPU-hours** (two kernels with 2 T4 each, about 50 min wall each). April step (only if passed): training 10 seeds about 0.8 h, attack and Job E sets about 1.5 h, white-box prepend about 0.7 h, about **3 GPU-hours**. Cap: 9 GPU-hours; stop and report if passed.

## 7. Known weaknesses (before results)

- The gate keeps the strict Job F margins; the R20 condition on fold 9 compares two noisy means, so pass or fail is still partly luck, though less than with 3 seeds.
- Seeds are paired only for initial weights; the padding draws of M3-A (stream 7500) differ from M3 (stream 7000).
- January validation is a proxy for April. A pass says M3-A may go to April, not that it works there.

## 8. April evaluations in this job

Gate step: **none**. April step (only if the gate is passed): one opening, as section 4.

## Deviations

(none yet)

## Outcome note (added after the fold-9 gate runs; no April number exists)

Fold 9 fails condition (ii): mean R20 0.435 < 0.473 - 0.02. The gate needs both folds, so the gate is failed whatever fold 4 shows. Section 4 is not run and April is not opened. No rule was changed after seeing results. Fold 4 is added as context when its kernel (queued at Kaggle) finishes.
