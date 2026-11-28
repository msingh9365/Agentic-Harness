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
