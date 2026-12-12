# STATUS: Job I (M3-A confirmation, 10 fresh seeds)

**Kaggle account of this job: `msingh9365`** (private kernels; private datasets of the earlier jobs: `es-folds`, `gs-fix-inputs`, `nebula-groupsplit`). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded here.

**GPU estimate (written before launch):** gate step about 3 GPU-hours (20 units of M3 + M3-A, about 9 min each); April step, only if the gate passes, about 3 GPU-hours. Cap 9 GPU-hours.

| time (UTC) | event |
|---|---|
| 2026-12-12 | Branch `gpu-m3a-seeds` from `main-results` (f247c11). `NOTES.md` (pre-registration), `baseline/m3a_gate.py` and its test committed BEFORE any training. Test also reproduces Job F's verdict from its seeds 0-2 (fold 9 fails on R20 only, fold 4 passes). |
| 2026-12-12 14:56 | Gate kernels pushed (GPU T4): `msingh9365/nebula-m3a-g9` (fold 9) and `msingh9365/nebula-m3a-g4` (fold 4); units m3ref,m3A; seeds 3-12; 3 epochs. At 14:58 g9 RUNNING, g4 QUEUED. |
| 2026-12-12 15:45 | g9 COMPLETE (about 45 min wall). Outputs (json, npz validation scores, logs) downloaded to `runs/mi_f9`, `runs/logs_f9`. g4 still QUEUED. |
| 2026-12-12 15:57 | Queue rule: g4 QUEUED 60 min on msingh9365, so ONE exact copy pushed as `manishsinghxdev/nebula-m3a-g4` (version 1 named the msingh9365 datasets, which that account cannot read; version 2 = the same script with that account's mirrors of the same datasets `es-folds`, `gs-fix-inputs`, `nebula-groupsplit`). First to finish is kept. |
| 2026-12-12 17:41 | Both fold-4 copies still QUEUED. Gate decided by fold 9 (FAIL); README, gate_fold9.md, gate.json written. April not opened. GPU used so far about 0.8 GPU-h. |
| 2026-12-12 20:42 | Both fold-4 copies still QUEUED after about 6 h (msingh9365) and 4.7 h (manishsinghxdev). Left queued; no more checks from this session. If one finishes later, its outputs can be added with `baseline/m3a_gate.py` (both folds). Does not change the gate result. |
