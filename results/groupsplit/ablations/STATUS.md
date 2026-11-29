# STATUS: ablations (Job B)

**Kaggle account of this job: `manishsinghxdev`** (private kernels and datasets; it holds the weights of the 2x2 cells and of the final M3). Two stored outputs of earlier jobs are on `msingh9365` (`nebula-fup-atk4`, `nebula-r1-m3score`); they are only READ. Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `msingh9365`; first to finish is kept, the other deleted; both recorded here.

| time (UTC) | event |
|---|---|
| 2026-11-29 | branch `gpu-ablations` from `nebula-baseline`; code, tests, CPU checks (mean == attention with q = 0: difference 0.0; natural padding: 800 of 800 edits correct) and NOTES.md committed and pushed (a0f070a) BEFORE any training |
| 2026-11-29 17:12 | training kernels pushed on `manishsinghxdev`: `nebula-abl-mean` (cells mn, mb; 20 runs) and `nebula-abl-nat` (cell nat; 10 runs); same code as the pre-registered commit plus the later scripts |
| 2026-11-29 18:12 | QUEUE RULE: both QUEUED for 60 min. ONE exact copy of each pushed on `msingh9365`: `nebula-abl-mean-b`, `nebula-abl-nat-b` (same job, arguments, datasets `gs-fix-inputs`, `nebula-groupsplit`). First of each pair to finish is kept, the other deleted. The job therefore touches both accounts. |
| 2026-11-29 20:12 | the two queue-rule copies started on `msingh9365` (the originals were still QUEUED); `nebula-abl-mean-b` COMPLETE 20:28 (14.4 min; mn and mb, 20 runs, failed [], exit 0), `nebula-abl-nat-b` COMPLETE 20:31 (18.3 min; 10 runs, failed [], exit 0). Both copies finished first: the originals `manishsinghxdev/nebula-abl-mean`, `nebula-abl-nat` (still QUEUED) were DELETED. Training outputs therefore come from `msingh9365`. No seed with April AUC < 0.6 in any new cell (collapse check only). |
| 2026-11-29 20:34 | weights of the new cells published as the private dataset `manishsinghxdev/gs-abl-w`; scoring kernel `manishsinghxdev/nebula-abl-score` pushed (all 8 models, 10 seeds, two GPUs; re-scores the comparison cells; natural-order sets for M3 and M3-natural) |
