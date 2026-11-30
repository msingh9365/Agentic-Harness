# STATUS: M3-T (Job D)

**Kaggle account of this job: `msingh9365`** (private kernels and datasets). Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `manishsinghxdev`; first to finish is kept, the other deleted; both recorded here.

| time | event |
|---|---|
| 2026-11-30 | branch `gpu-timeline-model` = `nebula-baseline` + `cpu-timeline-graph` + `gpu-ablations` + `gpu-r1-improve` + `cpu-order-tests` (4 merges, no conflicts); NOTES.md committed and pushed BEFORE any code of the job or any training |
| 2026-11-30 | builder `baseline/tm_build.py` reproduces the R0 tokens of 500 random January reports exactly (`checks_representation.json`, 0 failures); representation statistics in `representation.md` |
| 2026-11-30 | datasets (private, `msingh9365`): `tm-repr-t1`, `tm-repr-t2` (January only, no April rows, no April labels; 210 MB each) |
| 2026-11-30 | selection kernels (private, `msingh9365`, no queue delay, no copy on the other account): `nebula-tm-sel9` (fold 9, 29.1 min, exit 0), `nebula-tm-sel4` (fold 4, 29.5 min, exit 0); R0 fold-9 re-run reproduced the stored runs exactly (`checks_r0_determinism.json`) |
| 2026-11-30 | selection rule applied (`baseline/tm_select.py`): **no cell of T1 and no cell of T2 is eligible** (robustness guard, R100 on fold 9). `choice.json`: null for both. **Final step not run for either representation, as pre-registered. April was never opened: no April representation built, no April model trained or scored.** |
