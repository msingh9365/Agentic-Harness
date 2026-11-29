# STATUS: R1-improve (Job A)

**Kaggle account of this job: `msingh9365`** (all kernels of this job run on it; private kernels and datasets). The other account (`manishsinghxdev`) was used only to READ a stored output of an earlier job (`nebula-es-a`, the epoch-study M3 validation logits for Step 0, downloaded once, no kernel started there). Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `manishsinghxdev`; first to finish is kept, the other deleted; both are recorded below.

Datasets attached to every kernel (all `msingh9365`, private): `gs-fix-inputs`, `nebula-groupsplit`, `es-folds`.

| time (UTC) | event |
|---|---|
| 2026-11-28 14:44 | branch `gpu-r1-improve` from `nebula-baseline`; stored validation logits downloaded (`nebula-r1-sel-b`, `nebula-es-a`) |
| 2026-11-28 14:50 | Step 0 (CPU) done: `diag_windows.md` |
| 2026-11-28 14:52 | NOTES.md committed and pushed (c2bdb0d) BEFORE any training; code and implementation details pushed (7d2ca3d) |
| 2026-11-28 14:53 | smoke kernels `nebula-r1i-smoke9`, `nebula-r1i-smoke4` pushed (GPU, `--limit 600`, one epoch, all variants) |
| 2026-11-28 15:57 | QUEUE RULE: `msingh9365/nebula-r1i-smoke9` and `-smoke4` QUEUED since 14:53 (63 min). ONE exact copy of each pushed to `manishsinghxdev` (`nebula-r1i-smoke9-b`, `nebula-r1i-smoke4-b`; same job, arguments and datasets; the code bundle is the same r1i code plus the later-added selection script and tests). First of each pair to finish is kept, the other deleted. This means the job touches both accounts. |
| 2026-11-28 16:57 | all four smoke kernels still QUEUED (originals 4 h, copies 1 h); no other kernel is running on either account, so the wait is Kaggle's GPU queue. No training has run. |
| 2026-11-28 18:58 | all four smoke kernels still QUEUED (originals 6 h, copies 3 h). No training has run; nothing after Step 0 exists yet. |

## How to resume (everything below is ready and committed)
1. Smoke: `python baseline/kaggle/build_kernel.py --slug nebula-r1i-smoke9 --job r1i --args "--fold 9 --units b:5e-4 c:5e-4,c:1e-3 d:5e-4 --seeds 0 --epochs 1 --limit 600 --out /kaggle/working/out --tag r1i_smoke9" --datasets msingh9365/gs-fix-inputs,msingh9365/nebula-groupsplit,msingh9365/es-folds --gpu` (same for fold 4), then `kaggle kernels push -p baseline/kaggle/jobs/<slug> --accelerator NvidiaTeslaT4`. Pushed kernels: `msingh9365/nebula-r1i-smoke9`, `-smoke4`; copies `manishsinghxdev/nebula-r1i-smoke9-b`, `-smoke4-b` (queue rule). When one of a pair finishes, keep it and delete the other.
2. Step 1 (fold 9): `--job r1i --args "--fold 9 --units b:5e-4 c:5e-4,c:1e-3 d:5e-4 d:1e-3 --seeds 0 1 2 --epochs 3 --out /kaggle/working/out --tag r1i_f9"` (est. 2 GPU-h; may be split in two kernels). Then `python -m baseline.r1i_select --step 1 --runs <output>/r1i_f9 --out results/groupsplit/r1_improve`.
3. Step 2 (fold 4): `--fold 4 --units <the configurations of the two top cells> b:1e-3 --seeds 0 1 2 --epochs 3 --tag r1i_f4`, then `python -m baseline.r1i_select --step 2 --runs <output>/r1i_f4 --out results/groupsplit/r1_improve`. Step 3 only if `choice.json` says `improvement: true`.
| 2026-11-28 19:56 | QUEUE RULE result: the ORIGINAL smoke kernels `msingh9365/nebula-r1i-smoke9`, `-smoke4` started first (after about 7 h queued) and finished COMPLETE in 1.8 min each (exit 0, no STOP, all variants incl. the M3 init ran, windowing check passed). The copies `manishsinghxdev/nebula-r1i-smoke9-b`, `-smoke4-b` (still QUEUED) were DELETED. |
| 2026-11-28 19:58 | Step 1 kernels pushed on `msingh9365`: `nebula-r1i-f9-a` (b:5e-4, d:5e-4, d:1e-3; seeds 0-2; 3 epochs) and `nebula-r1i-f9-b` (c:5e-4 and c:1e-3 sharing one M3 init per seed; seeds 0-2; 3 epochs). |
| 2026-11-28 20:38 | `msingh9365/nebula-r1i-f9-a` COMPLETE (39.4 min, 9 runs, failed [], exit 0; b:5e-4, d:5e-4, d:1e-3, seeds 0-2). |
| 2026-11-28 20:58 | QUEUE RULE: `msingh9365/nebula-r1i-f9-b` QUEUED since 19:58 (60 min). ONE exact copy pushed on `manishsinghxdev`: `nebula-r1i-f9-b-copy` (same job, arguments, tag `r1i_f9b`). First to finish is kept, the other deleted. |
| 2026-11-28 22:27 | `msingh9365/nebula-r1i-f9-b` COMPLETE (35.5 min; c:5e-4 and c:1e-3 with 3 M3 inits; failed [], exit 0). It started at 21:49 (queued 1 h 51 min); the copy `manishsinghxdev/nebula-r1i-f9-b-copy` (still QUEUED) was DELETED. Step 1 numbers come from `msingh9365`. |
| 2026-11-28 22:28 | Step 1 selection run (`selection_fold9.md`, `step1.json`): only ONE cell is eligible, `d_lr1e-3` epoch 2. Step 2 kernel `msingh9365/nebula-r1i-f4` pushed: `d:1e-3` and the reference `b:1e-3` on fold 4, seeds 0-2, 3 epochs. |
| 2026-11-28 23:11 | `msingh9365/nebula-r1i-f4` COMPLETE (23.8 min incl. 22 min queue before start; 6 runs, failed [], exit 0; started 22:46). Step 2 run: `selection_fold4.md`, `epochs_fold4.md`, `choice.json`. Result: IMPROVEMENT FOUND by the pre-registered rule: `d_lr1e-3` epoch 2 (fold 9 +0.0259, fold 4 +0.1868 over R1-b). Step 3 may run. |
| 2026-11-28 23:46 | Step 3 final training `msingh9365/nebula-r1i-fin` COMPLETE (29.3 min, 10 seeds, d lr 1e-3, 2 epochs, all 75,298 January reports, padding pool = 21,507 fold-9 training benign reports; failed [], exit 0; no queue wait). The weights and unedited April logits were taken from its output; private dataset `msingh9365/gs-r1i-w` (weights, stored logits, ranking). |
| 2026-11-28 23:50 | APRIL OPENING (this job's only one): clean April logits of the chosen cell evaluated once (`baseline/r1i_eval.py`; `clean_tables.md`, `results.json`, `logits_r1d.npz`); no seed with AUC < 0.6, no STOP. |
| 2026-11-28 23:48 | `msingh9365/nebula-r1i-score` (attack scores, 13 sets, 10 seeds; COMPLETE 00:11, unedited = stored logits within 6e-6) and `msingh9365/nebula-r1i-wb` (white-box, seeds 0-2) started. |
| 2026-11-29 00:11 | `msingh9365/nebula-r1i-score` COMPLETE (22 min; 13 sets x 10 seeds; unedited = stored logits, max difference 5.7e-6). |
| 2026-11-29 00:43 | `msingh9365/nebula-r1i-wb` COMPLETE (55 min, seeds 0-2, exit 0; unedited = stored logits, max difference 3.8e-6). |
| 2026-11-29 00:50 | Tables, contrasts (`followups_contrast`), cluster intervals (`followups_ci`), seen/unseen (`gs_seen_unseen`, M3 / R1-b / R1-d only) built locally from stored scores; README written. No STOP. Nothing left running. Kernels are private; datasets private. |

**Kernel list of the job (all private):** `msingh9365/nebula-r1i-smoke9`, `-smoke4`, `-f9-a`, `-f9-b`, `-f4`, `-fin`, `-score`, `-wb`; deleted queue-rule copies on `manishsinghxdev`: `nebula-r1i-smoke9-b`, `-smoke4-b`, `nebula-r1i-f9-b-copy`. Dataset: `msingh9365/gs-r1i-w` (weights, stored April logits, ranking; private). Kernel run times: f9-a 39.4 min, f9-b 35.5 min, f4 23.8 min, fin 29.3 min, score 22 min, wb 55 min, smokes 1.8 min each; about 3.2 T4-hours of kernel time (two T4 per kernel), against an estimate of 6 and a stop at 9.
