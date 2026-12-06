# STATUS: dilution attack (Job E)

**Kaggle account of this job: `msingh9365`** (private kernels; datasets are the private ones of the earlier jobs). Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded here.

Datasets attached to both kernels (all `msingh9365`, private): `gs-fix-inputs` (call store, labels), `nebula-groupsplit` (fold-9 split), `gs-r1-w` (R1-b weights), `gs-r1i-w` (R1-d weights, ranking), `gs-fix-models` (M3, M4 weights, April logits).

| time (UTC) | event |
|---|---|
| 2026-12-02 | branch `dilution-attack` from `gpu-r1-improve` (d09e7b8); NOTES.md committed and pushed (aaad857) BEFORE any code or scoring |
| 2026-12-02 | CPU: edit builder `baseline/dilution.py` + `dil_sets.py`: all 15 sets for all 17,402 April reports built (no model), independent token check against `callstore.build_tokens`: 3,000 (set, report) pairs, 0 mismatches (`checks_sets.json`). CPU speed of the model measured: 377 windows/s, so scoring on CPU would take > 40 h: **GPU kernels** |
| 2026-12-02 | 40-report smoke tests on CPU for the four families and the white-box (8 reports, 3 steps): unedited scores = stored April logits (max difference 5.7e-6), incremental greedy score = full scoring (max difference 1.2e-6) |
| 2026-12-02 17:39 | kernels pushed on `msingh9365`: `nebula-dil-score` (4 families x 10 seeds x 15 sets) and `nebula-dil-wb` (R1-d and R1-b, seeds 0-2, 32 steps) |
| 2026-12-02 18:46 | QUEUE RULE: `msingh9365/nebula-dil-wb` QUEUED since 17:39 (67 min) while `nebula-dil-score` is RUNNING. ONE exact copy pushed on `manishsinghxdev`: `nebula-dil-wb-copy` (same job `dil_wb`, same arguments). Its first push (18:47) had no datasets attached because the datasets of this job are private to `msingh9365`; I then published ONE private dataset on `manishsinghxdev`: `gs-r1i-w` (an exact copy of `msingh9365/gs-r1i-w`: R1-d weights, stored April logits, ranking) and re-pushed the copy (version 2, 18:49) with `manishsinghxdev/gs-fix-inputs`, `nebula-groupsplit`, `gs-r1-w` (these three already existed there with the same sizes as the `msingh9365` ones) and the new `gs-r1i-w`. First of the pair to finish is kept, the other deleted. |
| 2026-12-02 19:27 | `msingh9365/nebula-dil-score` COMPLETE (107.3 min on 2 GPUs: r1d 72.2, r1 75.0, m3 79.7, m4 107.2 min; exit 0; started at once, no queue). `msingh9365/nebula-dil-wb` COMPLETE (22.0 min, exit 0; it had been QUEUED since 17:39, started about 19:05). Unedited scores = stored April logits for all four models (max difference 5.7e-6, limit 1e-4); no STOP.txt. |
| 2026-12-03 04:43 | `manishsinghxdev/nebula-dil-wb-copy` COMPLETE (21.3 min after it started). The ORIGINAL finished first (2026-12-02 19:27) and is the one used. Outputs of the copy are byte-identical to the original's (md5 of the six `wb_*.npz`). QUEUE RULE: the copy kernel and the dataset `manishsinghxdev/gs-r1i-w` made for it were DELETED on 2026-12-06. |
| 2026-12-06 | outputs downloaded; `dil_eval` (1,000 resamples, seed 0), `dil_fig`, `dil_subset` (post-hoc) run locally on the stored scores; README written. Nothing left running. Kernels and datasets are private. |

**Kernels of the job (all private):** `msingh9365/nebula-dil-score`, `msingh9365/nebula-dil-wb`; deleted queue-rule copy: `manishsinghxdev/nebula-dil-wb-copy` (+ its dataset `gs-r1i-w` on that account).
