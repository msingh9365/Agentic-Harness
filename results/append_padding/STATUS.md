# STATUS: Job F (append-inclusive padding, overlapping windows)

**Kaggle account of this job: `msingh9365`** (private kernels; datasets are the private ones of the earlier jobs). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded here.

| time (UTC) | event |
|---|---|
| 2026-12-07 | Step 0 done: `main-results` = `gpu-timeline-model` + merge of `origin/rope-test` (3f51fd2) + merge of `origin/dilution-attack` (de3e26b), no conflicts, pushed; `gpu-append-padding` created from it. |
| 2026-12-07 | `results/append_padding/NOTES.md` (pre-registration) committed (28e2e32) and pushed BEFORE any training. |
| 2026-12-07 | CPU: new code (append plan, stride windows, validation sets, trainer, selection) unit-tested (`baseline/tests/test_ap.py`, `test_ap_select.py`); CPU smoke run of all five cells (--limit 300, 1 epoch) and of both final modes: OK. |
| 2026-12-07 17:02 | Selection kernels pushed (GPU T4 x2): `msingh9365/nebula-ap-sel9` (fold 9) and `msingh9365/nebula-ap-sel4` (fold 4); cells m3ref, m3A, dref, dA, dAO; seeds 0-2; epochs 3. |
| 2026-12-07 20:33 | Both selection kernels COMPLETE (account msingh9365; no queue-rule copy needed). Outputs downloaded (json, npz, logs only). |
| 2026-12-07 | `ap_select` run (second windowed cell allowed by budget: yes; budget not binding). Result: m3A, dA, dAO have no eligible epoch. Step 3 (10 seeds, April) skipped for all cells per NOTES section 4. **April never opened; no April number exists.** GPU used: about 7 GPU-hours of the 30-hour cap. |
| 2026-12-07 | `choice.json`, selection tables and run records committed and pushed to `gpu-append-padding` (95d6d0d). README written. |
