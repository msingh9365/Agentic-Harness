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
