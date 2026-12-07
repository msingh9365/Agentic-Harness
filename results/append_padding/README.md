# Job F: does training with "append" padding close the append weakness?

**Short answer: this job did not get to the April test. No cell passed the January validation gate, so, by the rule written down before training, nothing was chosen and nothing was scored on April.** No April number exists for any Job F setting.

## Plain-English summary

- **Does training with append close the append weakness?** On January validation data it helps the detection of appended padding a lot for some cells (for example M3-A at epoch 3 catches 37 % of malware under 1,000 appended benign calls on fold 9, against 24 % for plain M3; on fold 4 the numbers are 68 % and 66 %). But the gate also asked that the model must not get worse on clean data or on prepended padding. Every cell broke at least one of those conditions on at least one fold, so no cell was allowed to go on. **The question is not answered by this job; the claim "append weakness fixed" is "not tested".**
- **Cost on clean data and prepending.**
  - M3-A: clean pAUC is about the same as M3 (fold 9 +2.7 points at epoch 3, fold 4 -0.2). It misses the gate only through random-20-prepend detection on fold 9: 45.4 % against a limit of 45.7 % (reference 47.7 % minus 2 points). The gate is strict, so I did not bend it.
  - R1d-A and R1d-AO: clean pAUC and random prepending detection were clearly worse than R1-d on fold 9 at every epoch (pAUC 5 to 12 points lower, R100 detection 7 to 27 points lower). On fold 4 R1d-A at epochs 2 and 3 was as good or better than R1-d, but fold 9 rules it out.
- **Do overlapping windows help?** On validation, R1d-AO (stride 256) was not better than R1d-A at catching appended padding (fold 9, A1000 at epoch 3: 22.3 % against 23.2 %; fold 4: 74.0 % against 72.6 %), and it lost more on random prepending. "Overlap helps" is "not tested" (neither cell was eligible).
- **Why the folds disagree.** Fold 9 and fold 4 are very different. R1-d on fold 4 already catches 63 % to 64 % of malware under 1,000 appended calls, but only 19 % on fold 9. Seeds also vary a lot (pAUC SD up to 0.07).

## What was run

- Pre-registration: `NOTES.md`, committed before the first training run.
- Validation only: January, folds 9 and 4, seeds 0, 1, 2, epochs 1 to 3, five cells (M3 reference, M3-A, R1-d reference, R1d-A, R1d-AO). Padding in training: half of the training reports edited, with k between 1 and 50 benign calls at the start, in the middle or at the end (one third each).
- Gate (NOTES.md section 4): on both folds the mean clean pAUC@1e-2 and the detection under random 20 and random 100 prepended calls may not be more than 2 points below the reference, and the padded-benign false-positive rate under 1,000 appended calls may not exceed 2 %.
- Result: `none eligible` for m3A, dA and dAO (`choice.json`). Per the pre-registered rule the final step (10 seeds, April) is skipped for all cells.
- The retrained references reproduce the stored R1-d runs (`reproducibility_refs.md`), so the gate compares like with like.

## Tables

- `selection_fold9.md`, `selection_fold4.md`: every cell, every epoch, mean over 3 seeds, plus paired differences to the reference.
- `choice.json`: for each cell and epoch, which conditions failed.
- `selection_runs/`: per-seed run records and validation scores (scores only, no padded reports).

Files named in the brief for the April stage (`clean.md`, `seen_unseen.md`, `attacks_*.md`, `greedy.md`, `contrasts.md`, `results.json`, the figure, `checks_*.json`, april scores) are **not produced**, because April was not scored.

## Limits

- Three seeds per fold and two folds only; seed-to-seed spread is large, and the 2-point margin is smaller than that spread for some cells. A different margin or more seeds could change which epochs pass. The M3-A near miss (0.3 points) shows this.
- Nothing here says whether appended-padding training helps on April; the January result is a reason to look further, not a result.
- The pre-registered rule was applied exactly; no threshold was changed after seeing the results.
- The final-step tools (`baseline/ap_attack.py`, `ap_eval.py`, `ap_final.py` and the others) were tested only on small local runs and have never been run on real April data.
