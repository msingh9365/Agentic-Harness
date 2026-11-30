# M3-T: M3 on a timeline input and with three extra fields (Job D)

## Summary in plain English

**The job stopped at the selection step. I can not say whether a timeline or the three extra fields help M3, because neither input passed the robustness check that I fixed before training.**

What was tested. M3 is the attention-pooling Transformer that reads the first 512 tokens of a report. I built two new inputs from the same January reports:

- **T1 (timeline):** each file, registry or process event is written inside the API call that caused it (matching from Job C). Events that cannot be matched stay in front.
- **T2:** T1 plus a short block in front of the API calls with the dropped files, the process events and the first 32 characters of written file data.

For each input I trained M3 with the same recipe (balanced padding, 3 epochs) at two learning rates, 1 to 3 epochs, 3 seeds, on two January validation folds (9 and 4). R0, the normal Nebula input, was the reference. The rule I wrote down before training: a setting may go on to the final step only if, on **both** folds, its robustness score R20 and R100 (validation malware with 20 or 100 benign calls put in front) is at most 0.02 below R0's. No setting of T1 and none of T2 met this. So, as the brief says, **I did not run the final step** (10 seeds, April, attacks, field attacks, order tests, contrasts). **April was never opened, and no April number exists for any setting.**

What the January validation numbers show (not a final answer, 3 seeds, no April):

- **T1 loses almost all robustness at 100 prepended calls.** R100 is 0.000 to 0.001 on both folds. R0 has 0.116 (fold 9) and 0.098 (fold 4). At 20 calls T1 is also lower on fold 9 (0.37 to 0.45 against 0.477), and on fold 4 (0.67 to 0.70 against 0.726). Clean pAUC is not better either: on fold 9 it is 0.44 to 0.47 against 0.464, on fold 4 it is 0.49 to 0.60 against 0.609.
- **T2 keeps R20, but loses R100 on fold 9.** On fold 9, R100 is 0.040 to 0.066 against 0.116. On fold 4 it is close to R0 (0.043 to 0.120 against 0.098), and many T2 cells would pass the guard on fold 4 alone. The guard needs both folds, and fold 9 fails every cell.
- **T2 clean pAUC looks a little higher on fold 4 (up to 0.651 against 0.609) but not on fold 9 (0.446 to 0.471 against 0.464).** The seed spread on a fold is 0.02 to 0.08, so this is within noise. I do not claim any gain.
- **Shortcut question (does the model lean on the three fields?):** not tested. It needs the final T2 models and the April field attacks. The January numbers can not answer it.

I did not change the guard after seeing the tables. If you want to look at the inputs under a different rule (for example, a looser guard, or a guard on the mean of the two folds), that is a new pre-registration and needs your decision; it would not be a rerun of this job.

## What was done and checked

| step | result |
|---|---|
| builder with options off reproduces the existing R0 tokens | 500 random January reports, token for token, 0 failures (`checks_representation.json`) |
| T1 / T2 API-name sequences equal R0; T1 attaches exactly Job C's matched events; T2 differs from T1 only in the front piece | passed (same file) |
| first 512-token window of every validation report equals the standard row | checked in every selection run (500 reports per fold) |
| re-run of R0 fold 9 equals the stored runs | max difference 0.0 (`checks_r0_determinism.json`) |
| selection kernels | `msingh9365/nebula-tm-sel9` (29.1 min), `nebula-tm-sel4` (29.5 min), both private, no queue delay |
| datasets | `msingh9365/tm-repr-t1`, `tm-repr-t2`, private, January only |

## The two inputs in numbers (`representation.md`)

| | R0 | T1 | T2 |
|---|---|---|---|
| median tokens per call | 5 | 5 | 5 |
| tokens in front of the first call, mean | 8.3 | 1.1 | 6.1 |
| calls completely inside the 512-token window, mean | 66.4 | 67.1 | 66.2 |
| reports whose model input differs from R0 | n/a | 32.6% | 32.7% |

T2's extra block exists in 12.7% of reports (median 33 tokens, about 8% of the window where it exists). For two thirds of the reports the model input of T1 and T2 is the same as R0's. So any difference from R0 comes from the other third.

## Selection tables (January validation only, mean of 3 seeds, no April)

Reference R0 (lr 1e-3, epoch 3): fold 9 pAUC@1e-2 0.4635, R20 0.477, R100 0.116; fold 4 pAUC 0.6094, R20 0.726, R100 0.098. Guard: R20 and R100 at least R0 minus 0.02 on both folds. Full tables with SD, AUC, TPR, BCE, train loss: `selection_fold9.md`, `selection_fold4.md`; the eligibility table and every number: `choice.json`.

| input | lr | epoch | pAUC fold 9 | R20 | R100 | pAUC fold 4 | R20 | R100 | eligible |
|---|---|---|---|---|---|---|---|---|---|
| R0 | 1e-3 | 3 | 0.464 | 0.477 | 0.116 | 0.609 | 0.726 | 0.098 | reference |
| T1 | 5e-4 | 1 | 0.447 | 0.374 | 0.000 | 0.554 | 0.688 | 0.001 | no |
| T1 | 5e-4 | 2 | 0.458 | 0.416 | 0.000 | 0.531 | 0.695 | 0.000 | no |
| T1 | 5e-4 | 3 | 0.455 | 0.433 | 0.000 | 0.573 | 0.683 | 0.000 | no |
| T1 | 1e-3 | 1 | 0.442 | 0.397 | 0.000 | 0.600 | 0.689 | 0.000 | no |
| T1 | 1e-3 | 2 | 0.474 | 0.449 | 0.000 | 0.494 | 0.670 | 0.001 | no |
| T1 | 1e-3 | 3 | 0.460 | 0.450 | 0.000 | 0.545 | 0.689 | 0.000 | no |
| T2 | 5e-4 | 1 | 0.454 | 0.368 | 0.040 | 0.604 | 0.722 | 0.120 | no |
| T2 | 5e-4 | 2 | 0.451 | 0.421 | 0.059 | 0.504 | 0.734 | 0.113 | no |
| T2 | 5e-4 | 3 | 0.450 | 0.429 | 0.063 | 0.645 | 0.730 | 0.105 | no |
| T2 | 1e-3 | 1 | 0.446 | 0.394 | 0.040 | 0.651 | 0.727 | 0.091 | no |
| T2 | 1e-3 | 2 | 0.471 | 0.446 | 0.056 | 0.609 | 0.731 | 0.099 | no |
| T2 | 1e-3 | 3 | 0.454 | 0.462 | 0.066 | 0.639 | 0.719 | 0.043 | no |

In `selection_*.md` the reason column names the first failing fold (fold 9). Every T1 cell also fails on fold 4 (R100 about 0). Every T2 cell fails on fold 9 through R100 (guard: at least 0.096); on fold 4 only the cell T2 lr 1e-3 epoch 3 fails (R100 0.043 against a guard of 0.078).

## Not produced

Because no cell was eligible, these files of the brief do not exist: `clean.md`, `seen_unseen.md`, `attacks.md`, `field_attacks.md`, `order_tests.md`, `contrasts.md`, `results.json`, the April logits and `checks_*` of the final step. The code for them is in the repository (`baseline/tm_eval.py`, `baseline/tm_field.py`, `baseline/tm_wb.py`, `baseline/abl_attack.py`, `baseline/abl_order/`) but was not run, and it is not tested on real April data.

## Limits

- Only 3 seeds per cell. The seed spread of the pAUC is 0.01 to 0.08, and a single fold has few validation malware reports, so a difference of a few points in pAUC is not resolved. The R100 differences (0.000 against 0.1) are large compared to this, but R100 values are small for R0 too.
- Only January, and two folds. This says nothing about April or about other months.
- The guard is strict by design: it is a robustness guard on a small number (R100 of R0 is 0.1). A different rule could give a different answer. I did not try any.
- T1 changes the model input for only about a third of the reports, and its events are matched to calls by order (Job C: supported for files and processes, weakly for registry keys). Wrong matches put an event on a wrong call.
- One tokenizer (trained on R0 text). The new keys `evt`, `cmd`, `file_data`, `dropped_files` are spelled with sub-word pieces.
- I did not look for the reason why T1 loses R100. A guess (not tested): calls with an attached event are longer and differ from the benign pool calls that are put in front, but this is only an idea.
- No malware was run or modified. The authors' package is used only through `patches/`.
