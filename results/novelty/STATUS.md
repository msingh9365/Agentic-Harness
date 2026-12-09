# STATUS: Job H (unfamiliar-report alarm)

**Kaggle account of this job: `msingh9365`.** Queue rule: kernel QUEUED > 60 min -> ONE exact copy on `manishsinghxdev`; keep the first to finish, delete the other; both recorded here.

## GPU estimate (written before launch)
Job G Part 1 measured the same 42 trainings: training seconds summed over runs 1.46 GPU-h, kernel wall time 61 min on T4 x2 (2.0 GPU-h of wall-clock GPU time).
- Training (42 LOFO runs, identical to Job G): about 1.5 GPU-h (sum of run times).
- New per model: embeddings of up to 75,298 January + 17,402 April reports (inference only, batch 512), kNN on 64-d vectors and Mahalanobis: about 0.5 to 1 GPU-min per model, 48 models = about 0.5 GPU-h.
- Setup per worker (pip, clone, data load): about 0.2 GPU-h over 4 workers.
- **Estimate: about 2.2 GPU-h of run time; counted as wall-clock GPU time of two kernels on T4 x2 (about 35 to 40 min each) about 2.6 GPU-h. I take 2.6 GPU-h as my estimate; stop and report if usage passes 3.9 GPU-h (+50%).**

| time (UTC) | event |
|---|---|
| 2026-12-09 14:58 | NOTES.md (pre-registration) and this estimate committed before any training or scoring run. |
| 2026-12-09 15:00 | Kernels pushed on `msingh9365` (GPU T4 x2): `nebula-nv-a` (shard 0) and `nebula-nv-b` (shard 1), 24 jobs each (21 LOFO runs + 3 reference scorings), datasets `gs-fix-inputs`, `gs-fix-models`, `nebula-groupsplit`. CPU smoke test of `nv_train` (M1 and M3 LOFO, both reference models, 400 rows) passed before launch. nv-a RUNNING at once; nv-b QUEUED. |
| 2026-12-09 15:29 | `nebula-nv-a` COMPLETE (26.7 min of jobs on T4 x2, `failed: []`). Small outputs downloaded (no weights). H1 for its 20 LOFO models: max difference 0.0 (exact); its 4 reference models reproduce the stored April logits exactly (0.0). `nebula-nv-b` still QUEUED. |
| 2026-12-09 16:02 | Queue rule: `nebula-nv-b` QUEUED for 62 min. ONE exact copy pushed on `manishsinghxdev`: `nebula-nv-b-copy` (same commit and arguments, shard 1 of 2). Its datasets are that account's copies of the same inputs (`manishsinghxdev/gs-fix-inputs`, `nebula-groupsplit`; final weights from `manishsinghxdev/gs-fix-m1` and `gs-fix-w-m3`, the same file names and sizes), because `msingh9365/gs-fix-models` is private to the first account. H1 and the stored-logit check guard against any difference. The first to finish is kept, the other deleted. |
