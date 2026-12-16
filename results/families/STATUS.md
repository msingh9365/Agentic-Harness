# STATUS: Job J (family classification)

**Kaggle account of this job: `msingh9365`.** Queue rule: kernel QUEUED > 60 min -> ONE exact copy on `manishsinghxdev` (its mirror datasets); keep the first to finish, delete the other; both recorded here.

## GPU estimate (written before launch)
Stage B timings (T4): ATT+bal 371 s for 6 epochs on 66,580 reports (about 1.0-1.2 min per epoch), v2-PE 182 s for 4 epochs (about 0.75 min per epoch).
- Step S: 10 MC-M3 runs x 5 epochs x 1.2 min + 10 MC-M1 runs x 5 x 0.7 min + validation scoring = **about 1.6 GPU-h** (about 0.8 h of a T4 x2 session).
- Step F: depends on the chosen epochs; at most 10 x 5 x 1.3 + 10 x 5 x 0.8 min + scoring of 3 x 17,402 reports per model = at most about 1.9 GPU-h.
- **Estimate about 3 GPU-h; stop and report above 4.5 GPU-h.**

## Local checks before launch (CPU, 2026-12-16)
- `fam_train --step S --limit 600` (MC-M3 balanced + MC-M1 plain, 5 epochs) ran end to end; validation logits [5, 200, 8] written; no April token loaded in step S (`x_test` set to None).
- `fam_train --step F --limit 300` with a dummy choice ran end to end (smoke numbers not read); the unedited April set equals `x_test` token for token (asserted).
- `fam_select` rule tested on synthetic runs (guard exclusion, one-SE tie -> fewer epochs, plain before balanced).

| time (UTC) | event |
|---|---|
| 2026-12-16 13:36 | Step S kernel `msingh9365/nebula-fam-s` pushed (GPU T4 x2): 20 runs (MC-M1, MC-M3 x plain, balanced x seeds 0-4), 5 epochs each, fold-9 validation logits only. Datasets `gs-fix-inputs`, `nebula-groupsplit`. |
| 2026-12-16 14:20 | `nebula-fam-s` COMPLETE: 43.3 min wall on T4 x2 (about 1.45 GPU-h), failed workers none. Outputs (json, logs) in `S_runs/`; validation logits kept outside the repo. |
| 2026-12-16 14:22 | `fam_select` applied once: **MC-M1 = plain, 2 epochs** (val macro-F1 0.664; tied: plain 5, balanced 5); **MC-M3 = balanced, 1 epoch** (0.608; tied: balanced 2). No cell hit the guard. `choice.json`, `selection_tables.md` committed before step F. Note: rat validation F1 is about 0 in every cell (one rat group on fold 9). |
| 2026-12-16 14:23 | Step F kernel `msingh9365/nebula-fam-f` version 1 pushed by mistake WITHOUT `baseline/fam_choice.json` in its code (a copy step failed); it cannot train (step F asserts the file). Version 2 with the file pushed at about 14:25 and is the run used. |
| 2026-12-16 ~14:40 | `nebula-fam-f` (version 2) COMPLETE: 16.2 min wall on T4 x2, failed workers none, 20 seed files. Version 1 (without the choice file) did not produce runs. |
| 2026-12-16 15:05 | `fam_eval` run ONCE (**April opening 38**): collapse guard passed; tables, results.json, figure, checks.json written. Binary M1/M3 April logits for Q4 from `gs-fix-models` (`m1|m3/seed<k>_april.npy`). |

**GPU usage.** Kernel runtimes 43.3 + 16.2 min on T4 x2 = about 2.0 GPU-h (estimate 3, stop limit 4.5): not exceeded. Training seconds summed over the final runs: MC-M1 15.7 min, MC-M3 11.9 min.
**Deviations:** (1) branch name `claude/project-thread-ab7m0q` instead of `gpu-families` (session rule; stated in NOTES before training); (2) step F version 1 was pushed without the choice file and could not train; version 2 is the only step-F run. No change to any design choice.
