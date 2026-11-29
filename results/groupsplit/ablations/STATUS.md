# STATUS: ablations (Job B)

**Kaggle account of this job: `manishsinghxdev`** (private kernels and datasets; it holds the weights of the 2x2 cells and of the final M3). Two stored outputs of earlier jobs are on `msingh9365` (`nebula-fup-atk4`, `nebula-r1-m3score`); they are only READ. Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `msingh9365`; first to finish is kept, the other deleted; both recorded here.

| time (UTC) | event |
|---|---|
| 2026-11-29 | branch `gpu-ablations` from `nebula-baseline`; code, tests, CPU checks (mean == attention with q = 0: difference 0.0; natural padding: 800 of 800 edits correct) and NOTES.md committed and pushed (a0f070a) BEFORE any training |
| 2026-11-29 17:12 | training kernels pushed on `manishsinghxdev`: `nebula-abl-mean` (cells mn, mb; 20 runs) and `nebula-abl-nat` (cell nat; 10 runs); same code as the pre-registered commit plus the later scripts |
| 2026-11-29 18:12 | QUEUE RULE: both QUEUED for 60 min. ONE exact copy of each pushed on `msingh9365`: `nebula-abl-mean-b`, `nebula-abl-nat-b` (same job, arguments, datasets `gs-fix-inputs`, `nebula-groupsplit`). First of each pair to finish is kept, the other deleted. The job therefore touches both accounts. |
