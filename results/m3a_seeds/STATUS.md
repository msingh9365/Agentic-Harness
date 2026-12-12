# STATUS: Job I (M3-A confirmation, 10 fresh seeds)

**Kaggle account of this job: `msingh9365`** (private kernels; private datasets of the earlier jobs: `es-folds`, `gs-fix-inputs`, `nebula-groupsplit`). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded here.

**GPU estimate (written before launch):** gate step about 3 GPU-hours (20 units of M3 + M3-A, about 9 min each); April step, only if the gate passes, about 3 GPU-hours. Cap 9 GPU-hours.

| time (UTC) | event |
|---|---|
| 2026-12-12 | Branch `gpu-m3a-seeds` from `main-results` (f247c11). `NOTES.md` (pre-registration), `baseline/m3a_gate.py` and its test committed BEFORE any training. Test also reproduces Job F's verdict from its seeds 0-2 (fold 9 fails on R20 only, fold 4 passes). |
