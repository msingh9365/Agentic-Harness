# Two thesis ablations: mean pooling (A) and natural-order padding (B)

**These are ablations.** Their settings are deliberately the settings of the cells they are compared with, and they were NOT tuned. A cell that looks worse here might do better with its own learning rate or epochs. Everything was written down before the first training run (`NOTES.md`).

## Summary in plain English

**A. Is it attention, or would plain averaging do?** Averaging does **not** do as well when the report is padded. On clean April data the two are the same: mean pooling with balanced padding (mean-bal) reaches pAUC@1e-2 of 70.4, attention with balanced padding 70.3 (difference +0.1 points, cluster interval -1.5 to +1.7). But under attack mean-bal is clearly weaker. With 50 LightGBM-chosen calls put in front, it detects 11.0% of malware against 44.6% for the attention cell (difference -33.7 points, interval -42.1 to -21.2, all 10 seeds down). With 50 random calls in front: 51.4% against 63.4% (-12.0, interval -16.4 to -5.9). By the rule I wrote down beforehand, I can say **attention pooling is needed beyond averaging for robustness to padding**, not for clean accuracy. Balanced padding still helps the mean model (mean-none -> mean-bal: +10.7 points under LightGBM-50, +41.1 under random 50 prepend, both resolved, 10 of 10 seeds up), so padding is needed with either head, but the mean head gets much less out of it. Why attention helps is not tested here; one reading that fits is that averaging dilutes the few malicious calls among the padded benign ones while a learned query can still pick them out. The order test says averaging does not remove order sensitivity either: shuffling the calls in the window costs mean-bal 4.3 points, M3 4.0, with the same verdict.

**B. Does the source of the padding matter?** A little for robustness, not for clean accuracy. M3 trained with natural-order padding (contiguous runs of real benign calls; M3-natural) has the same clean accuracy as M3: pAUC@1e-2 69.8 against 70.5 (-0.7, interval -3.2 to +2.0), detection at the clean 1% threshold 79.4% against 79.0%. Under random padding it is somewhat better: +4.1 points at 50 prepended random calls (interval +1.8 to +7.0), +2.9 at 100 (interval +0.9 to +6.2; both models still collapse at 100, 9.3% against 6.5%), and **+19.0 points under LightGBM-50 prepend** (54.2% against 35.1%, interval +11.6 to +25.7, 10 of 10 seeds up). Under natural-order padding attacks (20 and 50 calls, prepend and insert) it is equal to M3 in three of four sets and better in one (50 inserted: +3.9, interval +0.8 to +7.5). **Natural-order padding is not a stronger attack than random padding**: M3 detects 69.4% under natural 50 prepend and 65.1% under random 50 prepend, i.e. the natural attack is slightly weaker against M3, and equally weak against M3-natural (70.4% against 69.2%). The natural attack was built with the same rule as M3-natural's training padding, which favours M3-natural; even so the margin on the natural sets is small. Padded-benign false alarms of M3-natural are a bit higher under random 20 / 50 prepend (+0.4 and +0.7 points, resolved; 1.6% and 1.5%) and lower under natural insert.

## Tables (April, 10 seeds each; mean ± std over seeds)

Models: fn, an, fb, ab = the four cells of the 2x2 (flatten / attention x none / balanced; lr 1e-3, 1 epoch); M3 = the final M3 (attention, balanced, lr 1e-3, 3 epochs); **mn, mb = mean pooling without / with balanced padding (lr 1e-3, 1 epoch)**; **nat = M3 with natural-order padding (lr 1e-3, 3 epochs)**. Full tables: `clean.md`, `attacks.md`, `contrasts.md`.

### Clean

| model | pAUC@1e-2 | TPR@1e-3 | TPR@1e-2 (detection at the clean 1% threshold) | AUC | F1 at logit 0 | pAUC seen / unseen sequences |
|---|---|---|---|---|---|---|
| fn | 0.674 ± 0.035 | 0.509 | 0.796 | 0.9684 | 0.913 | 0.817 / 0.610 |
| an | 0.642 ± 0.078 | 0.495 | 0.749 | 0.9673 | 0.897 | 0.748 / 0.596 |
| fb | 0.695 ± 0.023 | 0.570 | 0.775 | 0.9608 | 0.897 | 0.839 / 0.626 |
| ab | 0.703 ± 0.018 | 0.574 | 0.781 | 0.9726 | 0.913 | 0.826 / 0.645 |
| M3 | 0.705 ± 0.025 | 0.567 | 0.790 | 0.9693 | 0.913 | 0.824 / 0.650 |
| **mn** | 0.675 ± 0.028 | 0.515 | 0.783 | 0.9696 | 0.906 | 0.768 / 0.636 |
| **mb** | 0.704 ± 0.018 | 0.570 | 0.786 | 0.9724 | 0.912 | 0.816 / 0.653 |
| **nat** | 0.698 ± 0.018 | 0.538 | 0.794 | 0.9696 | 0.912 | 0.795 / 0.653 |

### Attacks: detection of malware at the clean 1% threshold (%)

| edit set | fn | an | fb | ab | M3 | mn | mb | nat |
|---|---|---|---|---|---|---|---|---|
| unedited | 79.6 | 74.9 | 77.5 | 78.1 | 79.0 | 78.3 | 78.6 | 79.4 |
| random 20 prepend | 17.9 | 47.4 | 70.1 | 75.4 | 76.2 | 55.3 | 73.3 | 76.1 |
| random 50 prepend | 12.9 | 10.3 | 48.4 | 63.4 | 65.1 | 10.3 | 51.4 | 69.2 |
| random 100 prepend | 16.2 | 0.4 | 3.8 | 6.4 | 6.5 | 0.2 | 1.9 | 9.3 |
| random 200 insert | 21.9 | 14.5 | 40.3 | 47.5 | 44.3 | 16.4 | 42.5 | 44.5 |
| LightGBM 50 prepend | 6.2 | 0.7 | 3.1 | 44.6 | 35.1 | 0.3 | 11.0 | 54.2 |
| natural 20 prepend | - | - | - | - | 77.2 | - | - | 76.6 |
| natural 50 prepend | - | - | - | - | 69.4 | - | - | 70.4 |
| natural 20 insert | - | - | - | - | 75.3 | - | - | 76.4 |
| natural 50 insert | - | - | - | - | 69.3 | - | - | 73.2 |

Standard deviations over seeds and the padded-benign false-alarm rate of every cell are in `attacks.md` (under random 50 prepend: mb 0.48%, ab 0.76%, nat 1.51%, M3 0.84%; all models stay at or below about 1.6% except the flatten-none cell, which reaches 5.4% and, at 100 prepended calls, 9.9%).

### Pre-registered contrasts (points x100; cluster 95% interval; seeds going each way)

| contrast | clean pAUC@1e-2 | detection, LightGBM 50 prepend | detection, random 50 prepend |
|---|---|---|---|
| **mb - ab** (A: mean vs attention, both balanced) | +0.13 [-1.45, +1.74], 5 up / 5 down: no difference shown | **-33.7 [-42.1, -21.2]**, 0 up / 10 down | **-12.0 [-16.4, -5.9]**, 0 up / 10 down |
| **mb - mn** (A: padding effect for the mean head) | +2.91 [-0.47, +6.67], 9 up / 1 down: inconclusive | **+10.7 [+4.3, +22.2]**, 10 up / 0 down | **+41.1 [+32.0, +49.9]**, 10 up / 0 down |
| **nat - M3** (B: natural vs random padding in training) | -0.69 [-3.24, +1.97], 4 up / 6 down: no difference shown | **+19.0 [+11.6, +25.7]**, 10 up / 0 down | **+4.1 [+1.8, +7.0]**, 8 up / 2 down |

Descriptive extras (not used for any claim): mn - an clean pAUC +3.3 [+1.5, +4.9] (resolved higher, but `an` has the largest seed spread of the 2x2 cells, SD 0.078); mb - fb clean AUC +1.2 [+0.4, +2.4]. Other sets of the contrasts, including every natural-order set and the padded-benign false-alarm differences, are in `contrasts.md`. "No difference shown" means the whole interval lies within +-5 points, which is a wide margin.

### Order test on mean-bal (Test 1, window shuffle; `order_test_mean.md`)

| model | window shuffle (a) | local shuffle of 5 (b) | reversal (c) | full shuffle (d, reference) |
|---|---|---|---|---|
| M3 | 4.03 [1.83, 6.67] resolved; in between | 0.43, bag-like | 1.96, in between | 13.33 |
| mean-bal | 4.35 [1.40, 7.90] resolved; in between | 0.72, bag-like | 2.62, in between | 13.35 |

(drop in pAUC@1e-2 in points, i.e. how much the score falls when the order is changed; cluster interval of the drop.)

## Checks (all passed; a failed check would have written `STOP.txt`, none exists)
- Mean pooling equals attention pooling with q = 0: maximum absolute difference 0.0 on 100 validation reports, same seed gives the same initial weights (`checks_mean_equals_attention_q0.json`).
- Natural-order padding on the real call store: 800 of 800 edits (200 April reports, k 20 / 50, prepend and insert) build identically with `build_fast` and `build_tokens`, totals equal original plus added tokens, the added calls of single-run edits are a contiguous slice of the pool report's own tokens (`checks_natural_padding.json`).
- Re-score of the comparison cells (fn, an, fb, ab, final M3) reproduces the stored attack scores on every shared set and all 10 seeds, maximum difference 3.1e-5, identical token counts (`checks_rescore.json`); the unedited scores of all eight models equal their stored April logits exactly (maximum difference 0.0, `checks_unedited_*.json`).
- No seed of a new cell with April AUC below 0.6.
- Order test: the rebuilt unedited reports reproduce the stored logits of every mean-bal seed (7.6e-6) and the rows of `x_test` token for token.

## Limits
- **Shared, untuned settings, by design.** Mean pooling was trained at lr 1e-3 for 1 epoch (the 2x2 budget, chosen over the four 2x2 cells, not for the mean head); natural padding at M3's p, k range and 3 epochs. The gap between mean and attention under attack could be smaller or larger with their own settings.
- **One test month, 10 seeds per cell, one tokenizer.** The clean differences between cells are small compared with the seed spread; most clean contrasts are inconclusive. The robust differences are large and in the same direction in all or nearly all seeds, but each rests on one attack family.
- **Many contrasts, no correction.** About 80 intervals are in `contrasts.md`; "resolved" is a screening rule. The claims above use only the contrasts named in `NOTES.md` section 5.
- **The LightGBM-50 attack is one fixed list of 50 calls** and M3's own result on it varies a lot between seeds (35.1 ± 13.3); the +19.0 for natural-order training is large and consistent in direction, but it is one attack.
- **The natural-order attack is built with the same rule as natural-order training**, so M3-natural sees its own training distribution; a natural-order attacker with another source of runs (for example a longer program, or a different benign family) was not tried.
- **Natural padding does not remove the 512-token cliff**: at 100 prepended calls both M3 and M3-natural detect under 10%.
- The 2x2 cells and the final M3 were trained for the earlier jobs with other budgets (1 vs 3 epochs); the comparisons within a budget (mb vs ab vs mn, nat vs M3) are the matched ones.
- The order test only measures sensitivity to the arrangement inside the first 512 tokens.

## Accounts and deviations (every one; `STATUS.md` and `NOTES.md` have the details)
1. The job account is `manishsinghxdev`, but queue-rule copies on `msingh9365` finished first for both training kernels (`nebula-abl-mean-b`, `nebula-abl-nat-b`) and for the scoring kernel (`nebula-abl-score-b`; the 2x2 and M3 weights were first republished there as private datasets); the originals were deleted. So training and scoring outputs come from `msingh9365`.
2. Stored attack scores of the 2x2 cells lack `random_100_prepend` and `random_200_insert`: the comparison cells were re-scored for all sets (verified against the stored arrays where both exist).
3. While checking for collapsed seeds I printed the mean April AUC of the two mean-pooling cells (0.970 and 0.972) before M3-natural had finished training; no decision depended on it.
4. The order-test scripts were vendored from branch `cpu-order-tests` (commit 4c153dc) with the model key `mb` added.

## Files
`NOTES.md` (pre-registration, committed first), `STATUS.md`, `clean.md`, `attacks.md`, `contrasts.md`, `order_test_mean.md` (+ `order_test/`: scores, figure, metrics), `results.json`, `logits_ablations.npz` (April logits of mn, mb, nat), `scores/` (attack scores of mn, mb, nat and of M3 on the natural sets; the re-scores of the 2x2 cells equal the stored ones), `runs/` (per-seed training records), `checks_*.json`. Code: `baseline/pe.py` (`pool_mode="mean"`), `baseline/make_pad.py` (natural-order plans), `baseline/inmem_pad.py`, `baseline/v2pe.py` (`--pad-kind`), `baseline/gs_2x2.py` (cells mn, mb, nat), `baseline/abl_checks.py`, `abl_attack.py`, `abl_assemble.py`, `abl_eval.py`, `baseline/abl_order/`, tests in `baseline/tests/test_ablation_pad.py`.
