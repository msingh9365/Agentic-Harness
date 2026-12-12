# STATUS: Job G (drift)

**Kaggle account of this job: `msingh9365`.** Queue rule: kernel QUEUED > 60 min -> ONE exact copy on `manishsinghxdev`; keep the first to finish, delete the other; both recorded here.

## GPU estimate (written before launch)
Measured earlier (Stage I, T4 x2): M1 10 seeds 6.4 min wall (about 1.3 GPU-min per run), M3 10 seeds 19.8 min wall (about 4 GPU-min per run, 3 epochs).
- Part 1: 21 M1 runs x 1.3 + 21 M3 x 4 + D1 (2 runs, 5.3) = about 117 GPU-min plus April scoring = **about 2.1 GPU-h** (about 1.1 h of kernel quota on two GPUs).
- Part 2: 100 fine-tunes on about 16,500 rows each (1/5 of an epoch): about 0.4 to 0.7 GPU-min each incl. TEST scoring, plus base scoring and data loading per process = **about 1.2 GPU-h** (about 0.6 h of kernel quota).
- **Total about 3.3 GPU-h (about 1.7 h of kernel quota); the brief says about 4 GPU-h. I take 3.5 GPU-h as my estimate; stop and report if usage passes 5.25 GPU-h (+50%).**

| time (UTC) | event |
|---|---|
| 2026-12-08 18:58 | Kernels pushed on `msingh9365` (GPU T4 x2): `nebula-dr-p1` (Part 1: D1 + 42 LOFO runs, seeds 0-2) and `nebula-dr-p2` (Part 2: 100 fine-tunes, seeds 0-4). Datasets `gs-fix-inputs`, `nebula-groupsplit`, `gs-fix-models`. CPU smoke tests of both parts and a padding-equality test passed before launch. |
| 2026-12-08 19:14 | `nebula-dr-p2` COMPLETE (16 min runtime). |
| 2026-12-08 19:59 | `nebula-dr-p1` COMPLETE (61 min runtime; both kernels started immediately, no queue wait, no copy on the other account). D1 reproduction exact (max diff 0.0 for M1 and M3). |
| 2026-12-08 | Outputs downloaded (json, npy, npz, logs); `dr_eval1` and `dr_eval2` run once with 1,000 resamples; all checks passed; no STOP.txt. **April openings 35 (Part 1) and 36 (Part 2, TEST rows).** README written. |

**GPU usage.** Kernel runtimes 61 + 16 min = 1.3 h of kernel quota on two T4 each; training seconds summed over runs 1.46 h (Part 1) + 0.40 h (Part 2) = about 1.9 GPU-h; wall-clock GPU time (2 GPUs x 77 min) about 2.6 GPU-h. Estimate was 3.5 GPU-h (stop limit 5.25): not exceeded.
**Deviations:** none. Leave-one-out models, fine-tunes and evaluations ran exactly as pre-registered.
