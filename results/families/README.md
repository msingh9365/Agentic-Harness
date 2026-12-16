# Job J: which kind of malware is it? (8-class family classification)

**Summary in plain English.** We trained the two final detectors, M1 (Nebula's flatten head) and M3 (attention pooling + balanced padding), again as **8-class models**: benign or one of 7 malware types (backdoor, coinminer, dropper, keylogger, ransomware, rat, trojan). We also trained a LightGBM that only counts API names, as a floor. Everything was chosen on January data. April was opened once (opening 38).

- **Q1, main question: is MC-M3 better than MC-M1?** MC-M3 has an April macro-F1 of **65.9** and MC-M1 has **63.0**, a gap of +2.9 points. MC-M3 is ahead in 8 of 10 seeds, but the cluster interval is [-4.4, +7.8]. So the result is **not resolved**. The 10-seed ensembles are further apart (69.9 vs 64.2), but this comparison is descriptive.
- **Both Transformers beat the API-count LightGBM by a wide margin.** LightGBM gets macro-F1 48.9. That is 14 points below MC-M1 and 17 below MC-M3, and both gaps are **resolved**. Almost all of the gap comes from April reports with an API sequence never seen in January (unseen: -19 and -23 points, resolved). On seen reports, all three models are equal (not resolved).
- **Keylogger shows the biggest difference.** MC-M3 finds 86% of the keyloggers, and MC-M1 finds only 24%: MC-M1 calls 65% of them benign. Caveat: MC-M3 was also trained with class-weighted loss, which validation chose, while MC-M1 uses plain loss. So this gain may come from the weights and not from the architecture.
- **Hardest families.** For both models, dropper (F1 26-37, only 252 April reports, often mistaken for trojan) and rat (F1 52-54, often mistaken for keylogger or coinminer) are the hardest. Backdoor and benign are the easiest.
- **Q3, padding.** With 20 benign calls added at the front, MC-M1 falls to macro-F1 **20.0**, but MC-M3 keeps **61.3** (+41 points, **resolved**). With 100 calls, every model fails (12-18). This is the same cliff we saw for detection.
- **Q4, using the 8-class model as a malware detector.** The 8-class models are worse detectors than the binary final models. On pAUC@1e-2, M1 loses 12 points and M3 loses 21 points (cluster intervals exclude 0; descriptive). If you need a malware / not-malware answer, keep the binary model and add the family model after it.

## What was run

| step | what | result |
|---|---|---|
| S (January only) | fold-9 training part, seeds 0-4, 5 epochs; choice of plain vs class-weighted loss and of the epoch by validation macro-F1 (one-SE rule) | MC-M1: plain loss, 2 epochs (val 0.664). MC-M3: class-weighted loss, 1 epoch (val 0.608). `selection_tables.md`, `choice.json` |
| F | the chosen cells on all of January, seeds 0-9; April logits for clean, 20 and 100 random prepended benign calls | `F_runs/` (json, logs) |
| LGBM-MC (CPU) | the C1' API-count features, 8 classes, fixed settings, one deterministic model | fold-9 val 0.559 (context only); `lgbm/` |
| evaluation | `baseline/fam_eval.py`, run once | `tables.md`, `results.json`, `fig_confusion.png`, `checks.json` |

![confusion matrices](fig_confusion.png)

## Main table (April, macro-F1 in points, mean ± sd over 10 seeds)

| set | MC-M1 | MC-M3 | LGBM-MC |
|---|---|---|---|
| all April | 63.0 ± 4.7 | 65.9 ± 3.2 | 48.9 |
| April-seen (6,329) | 65.4 ± 7.9 | 62.7 ± 6.1 | 64.4 |
| April-unseen (11,073) | 56.6 ± 4.1 | 60.6 ± 3.5 | 37.8 |
| 20 calls prepended | 20.0 ± 1.1 | 61.3 ± 3.6 | 35.0 |
| 100 calls prepended | 17.7 ± 0.8 | 16.0 ± 1.0 | 12.0 |

Other numbers on all April (descriptive): balanced accuracy MC-M1 61.2, MC-M3 69.4, LGBM 47.7. Malware-only macro-F1, which asks "if it is malware, which kind?": 61.6 / 66.0 / 48.2. All contrasts, per-class recall, precision and F1, and confusion matrices are in `tables.md`.

**The trade-off of class weights (descriptive).** MC-M3 labels 17% of benign reports as some kind of malware, while MC-M1 does this for only 4%. In return, MC-M3 finds more of the small classes: keylogger, ransomware and rat.

## Limits

- **The comparison is not pure architecture.** Validation chose class-weighted loss for MC-M3 and plain loss for MC-M1. This was pre-registered as a free choice, so the Q1 contrast is "each recipe at its best validation setting".
- **Validation is weak for rat and keylogger.** On fold 9, rat is one group and keylogger two groups; validation rat F1 was about 0 in every cell. This is true for every fold of the split. The epoch and weight choice rests mostly on the other families.
- **Dropper has only 252 April reports**, so its numbers are noisy.
- **The cluster bootstrap is wide.** There are 2,509 April `hash_apis` groups and a few large ones dominate, so it is much wider than the stratified interval. The claim rule needs both intervals to exclude 0.
- April has been opened many times before (this is opening 38). It is not an untouched holdout.
- The padding sets use the Stage J sampler. LGBM sees only counts, so its padding numbers are not directly comparable with the 512-token Transformers.
- Results are preliminary, to be re-run on the author's own Kaggle account, as for all GPU results.

## Pre-registered expectations vs outcome

- "Rat and keylogger are the worst": **partly.** Rat is among the worst. Keylogger is the worst class for MC-M1 but good for MC-M3. Dropper is the worst F1 overall.
- "Dropper / trojan / backdoor get mixed up": **yes for dropper → trojan** (16-24%), and mostly not for backdoor.
- "April-unseen is much lower": **yes for MC-M1 (-9 points) and LGBM (-27)**. For MC-M3 it is only -2.
- "MC-M3 keeps more macro-F1 under 20 prepended calls": **yes, resolved.**
- "Balanced weights help small-class recall and cost precision": **consistent with MC-M3's pattern.** This is not a controlled test.

GPU use: step S 43 min and step F 16 min on T4 x2, about 2.0 GPU-h in all (estimate 3, stop limit 4.5). Details are in `STATUS.md`.
