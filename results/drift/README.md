# Job G: how do our detectors handle malware they have never seen? (drift)

Plain-English summary first, then the numbers. All recipes were fixed in `NOTES.md` before any training run; nothing here was used to choose a model or a setting. Details of every table are in `lofo_tables.md` and `labels_tables.md`.

## What the job found, in plain words

**Part 1, leave one family out (3 seeds).** When a model has never seen a malware family, it almost stops detecting it. On the family it never saw, normalised pAUC@1e-2 drops from about 0.6 to 0.8 (models trained on all of January) to **0.06 to 0.60** for M1 and **0.07 to 0.60** for M3. Every one of the 14 model-family gaps is "resolved" (interval excludes 0) and every seed goes down. The drop is not a general loss of quality: on the rest of April (other families plus benign) the leave-one-out models stay at AUC 0.94 to 0.98.

| held-out family | M1 gap in pAUC (points) | M3 gap (points) | M3 loses less by (points) [cluster 95% CI] |
|---|---|---|---|
| backdoor | -49.6 | -37.7 | +11.9 [-1.6, +27.0] (not resolved) |
| coinminer | -58.5 | -50.6 | +7.9 [-7.4, +25.5] (not resolved) |
| dropper (252 reports) | -22.5 | -13.2 | +9.3 [-1.0, +19.0] (not resolved) |
| keylogger | -62.9 | -70.7 | -7.8 [-16.0, +12.4] (not resolved) |
| ransomware | -47.4 | -53.0 | -5.6 [-11.1, -1.1] (**resolved: M3 loses more**) |
| rat | -42.7 | -20.9 | +21.9 [+3.3, +32.0] (**resolved: M3 loses less**) |
| trojan | -51.9 | -38.2 | +13.7 [+1.2, +26.6] (**resolved: M3 loses less**) |
| **mean of 7** | -47.9 | -40.6 | **+7.3 [+2.1, +12.5] (resolved: M3 loses less)**, 3 of 3 seeds |

- **Does M3 hold up better than M1 on a new family?** A little, on average: 7.3 points less loss (interval excludes 0, all three seeds agree). But it is not a clean win: per family only rat and trojan are resolved in M3's favour, ransomware is resolved against it, and the other four are not resolved. M3 still loses 41 points on average, so attention pooling with balanced padding does not solve the problem.
- **My written expectation** (keylogger and rat lose the most) was half right: keylogger loses the most (pAUC falls to 0.06 to 0.07, AUC to 0.69 to 0.78). Rat was not among the worst (M3 keeps 0.53). Coinminer and ransomware also fall almost to the floor (0.07 to 0.14).
- Limits: only 3 seeds per cell (so "3 up / 0 down" is the most a seed count can show); dropper has 252 April reports and a wide interval; the gap compares a model trained without the family against the final model on the same seed index, which also contains ordinary training noise (per-seed SD of the reference is 0.01 to 0.09).

**Part 2, a small labelling budget (5 seeds, TEST half of the B1 split).** Labelling 50 to 500 April reports and fine-tuning briefly helps **a little for M1 and hardly at all for M3, and not at all that I can resolve on the unseen part of April.**
- **A control matters.** Fine-tuning the final M1 on a random 20% of January alone (no new labels) already raised pAUC by +4.0 points over the base model (resolved, 5 of 5 seeds; M3: +1.3, not resolved). So part of any gain is just "more training", not new labels.
- **What the labels add on top of the control (all of TEST):** M1 +1.9 to +2.9 points at k = 50 (random), 200 and 500 (6 of 9 strategy-k cells resolved; the others point the same way). M3 +0.5 to +0.7 (3 of 9 resolved). **On TEST-unseen none of the 18 contrasts with the control is resolved** (M1 point estimates +1 to +2 points).
- **Uncertain choice does not beat random.** No contrast "uncertain minus random" or "uncertain + diverse minus random" is resolved in favour of the smart choice; at k = 50 for M1 the uncertain choice is resolved worse than random (-3.0 points). The uncertain reports are strongly skewed: 70 to 90% of them are malware and (for M1, k = 50) they come from only 16 groups on average, so they teach little that is new. Taking at most one report per group (uncertain + diverse) spreads them over 50 to 500 groups but does not help either.
- **M3 minus M1:** not resolved at any point (point estimates -1 to -3 points after fine-tuning: M1 gains more from fine-tuning than M3 does).
- **My written expectation** (labels help most on TEST-unseen; uncertain beats random at small k) is **not supported**.
- Figure: `fig_labels_vs_k.png` (pAUC@1e-2 against k, mean ± SD over 5 seeds, dotted line = base model).

## What was run

- **Models.** M1 = final v2-PE recipe (flatten head, lr 2e-3, 1 epoch). M3 = final ATT+bal recipe (attention pooling, balanced padding p 0.5, k from 1 to 50, prepend / insert 50/50, lr 1e-3, 3 epochs). Corrected tokenizer `bpe50k_fix`. Same code path as `baseline/v2pe.py`, new driver `baseline/dr_train.py`.
- **Check D1:** the same code with nothing removed, seed 0, reproduces the stored final April logits **exactly** (maximum difference 0.0 for M1 and M3). So the leave-one-out models differ from the final ones only by the removed family.
- **Part 1:** 7 families x 2 models x 3 seeds = 42 runs, trained on all January except the malware of one family (all 24,668 benign reports stay; asserted per run). Scored once on all 17,402 April reports. Compared with the stored final M1 and M3, seeds 0 to 2. Cluster bootstrap over `hash_apis` groups (1,000 resamples, seed 0, thresholds recomputed); one draw of the whole April set serves all families.
- **Part 2:** B1 split (ADAPT 8,960 / TEST 8,442, sha256 c9808ac8...). Three ways to pick k reports from ADAPT (random; closest to the 1% January-benign threshold; the same with at most one report per group), k = 50, 200, 500, plus a control with no ADAPT reports; fine-tuning on a random 20% of January + the k reports repeated about 1,500 / k times, 1 epoch, lr 1/10 of the original; 100 fine-tunes (2 models x 5 seeds x 10). Scored on TEST only.
- **Checks (all passed, `checks_lofo.json`, `checks_labels.json`):** no report of the held-out family in any training set, benign count 24,668, row counts; D1; every leave-one-out model has clean-set AUC above 0.93 (guard 0.6); base logits recomputed in the kernel equal the stored ones (difference 0.0 to 5.7e-6); chosen reports are ADAPT rows and never TEST rows; the 20% January sample is the same for both models of a seed (sha256 compared); lowest TEST AUC of any fine-tune 0.955 (guard 0.6). No STOP.txt exists.

## Limits

- Part 1 has 3 seeds, Part 2 has 5; recipes are fixed and untuned (a different learning rate, epoch count or repeat factor could change how much labels help).
- The B1 TEST half was already opened once by B1 (NOTES 30.4); here it is opened a second time, for a different question. No choice was made from it.
- Part 2's gain over the control is small compared with the seed-to-seed spread (SD 0.02 to 0.04 in pAUC); only paired differences (same seed index) with cluster intervals are interpreted. The cluster interval measures the finite set of April groups; the seeds cover training noise.
- "Uncertain" uses the base model's January-benign 1% threshold, which sits far from where many April reports score; this made the uncertain sets mostly malware from few groups (see above). Other definitions of "uncertain" were not tried.
- Detection of M3 is nearly constant (0.73 on TEST) while its pAUC moves; the table shows both.
- No April number was used to pick any setting; April openings of this job: 35 (Part 1, once per leave-one-out model) and 36 (Part 2, TEST rows, once per fine-tuned model).

## Files

`NOTES.md` (pre-registration), `STATUS.md` (account, kernels, GPU time), `lofo_tables.md`, `results_lofo.json`, `labels_tables.md`, `results_labels.json`, `fig_labels_vs_k.png`, `checks_lofo.json`, `checks_labels.json`, `scores_lofo.npz` and `scores_labels_test.npz` (scores only), `runs/` (per-run json records), `logs/` (kernel logs). Code: `baseline/dr_train.py`, `dr_eval1.py`, `dr_eval2.py`, `dr_groups.npz`.
