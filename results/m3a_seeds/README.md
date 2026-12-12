# Job I: does M3-A pass the January gate with 10 fresh seeds?

**Short answer: no. M3-A fails the gate on fold 9 again, now by 1.8 points instead of 0.3, so April was not opened.** The gate needs both folds to pass, so the fold-4 result cannot change this. The fold-4 kernel was still waiting in the Kaggle queue when this was written, and it is added below as context only.

## Plain-English summary

- **What was tested.** Job F's M3-A (M3 trained with padding that may also go at the end of a report) at epoch 3, against a freshly trained M3 with the same seeds. Ten new seeds (3-12), because seeds 0-2 showed the near miss and should not count twice. The rule is Job F's gate, unchanged (`NOTES.md` section 3).
- **Why it fails.** With 20 random calls put in front of a report, M3-A catches 43.5 % of the validation malware and M3 catches 47.3 %. The limit is 45.3 %. Seed by seed, M3-A is lower in 8 of the 10 seeds, and the paired difference is -3.8 points (95 % interval -6.2 to -1.3). So the Job F near miss was not bad luck; there is a real cost on short prepends.
- **What M3-A still does better.** Under 100 prepended calls it catches +5.2 points more malware (10 of 10 seeds better), and under 1,000 appended calls +4.0 points (8 of 10). Clean pAUC@1e-2 is the same (-0.3 points). The append gain is much smaller than the +13 points of Job F's three seeds, which were a lucky draw.
- **What this means for the thesis.** Training with appended padding trades a little short-prepend robustness for some long-prepend and append robustness on January. By the rule written before training, it does not go to April, so the claim "append weakness fixed" stays **not tested**. This closes the M3-A line.

## Numbers (fold 9, epoch 3, mean over 10 seeds)

See `gate_fold9.md` for all numbers, the seed SDs, paired intervals and the pooled 13-seed view (context only). Pooled over 13 seeds the picture is the same: R20 -3.4 points [-5.3, -1.5], A1000 +6.1 [+2.3, +9.9], clean pAUC +0.4 [-0.8, +1.6].

Note: for M3 (first 512 tokens only), the A200, A1000 and IL sets give the same score, because padding added after the first window cannot change the first window, except in short reports.

## What was run

- Pre-registration `NOTES.md`, gate script `baseline/m3a_gate.py` and its test (which reproduces Job F's verdict from seeds 0-2) were committed before any training.
- Kernels `msingh9365/nebula-m3a-g9` (fold 9, finished in about 45 min) and `nebula-m3a-g4` (fold 4, queued; queue-rule copy on `manishsinghxdev`). See `STATUS.md`.
- Validation only. No April label, token array or logit was opened.

## Limits

- One fold decided the result. Fold 4 is still pending.
- January validation is a proxy for April. M3-A might behave differently on April, but by the pre-registered rule that is not tested.
- The padding draws of M3-A and M3 come from different random streams. The seeds pair only the starting weights.
