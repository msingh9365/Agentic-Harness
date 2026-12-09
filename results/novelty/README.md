# Job H: can an "unfamiliar report" alarm catch malware families the model never saw?

Plain-English summary first, then the numbers. Every setting was fixed in `NOTES.md` before any training or scoring run; nothing here was chosen from April numbers. Full tables: `novelty_tables.md`; all numbers: `results.json`.

## What the job found, in plain words

**No. Spending half of the false-alarm budget on "this report looks unfamiliar" does not catch more of a never-seen family. For M3 it catches less.**

The idea: Job G showed that a model trained without a malware family mostly calls that family benign. So besides the malware score, we asked a second question, "is this report far from everything the model saw in training?" We measured "far" on the model's internal 64-value vector (the input of its last layer) in two ways: N1 = average distance to the 10 closest training reports, and N2 = Mahalanobis distance to the benign and malware centres. A control, N0 = "the score is close to the decision line", was expected to fail.

**Main claim (C1): combined alarm (score at 0.5% + novelty at 0.5% of April benign) minus the score alone at 1%, detection of the held-out family, mean of 7 families, 3 seeds:**

| model | score alone @1% | combined with N1 | N1 minus alone [cluster 95% CI] | combined with N2 | N2 minus alone |
|---|---|---|---|---|---|
| M1 | 32.5% | 34.4% | +1.9 [-3.3, +5.0], 2 up / 1 down, **not resolved** | 31.7% | -0.7 [-5.9, +3.7], not resolved |
| M3 | 40.6% | 33.1% | **-7.4 [-12.5, -3.2], 0 up / 3 down, resolved worse** | 33.0% | **-7.5 [-12.5, -3.2], resolved worse** |

- **Per family, no gain is resolved for either model or either distance.** For M3 the combined alarm is resolved worse on backdoor (-19.6 points), rat (-22.0) and trojan (-5.9). M1's point estimates go up for trojan (+9.3) and rat (+5.8), but neither is resolved.
- **The other, already-seen families also lose:** combined minus alone is -2.0 (M1, N1) to -3.2 (M3, N2) points on average, all resolved worse. The novelty half of the budget costs real detection and buys nothing back.
- **M3 minus M1 on the main claim:** -9.4 [-14.2, -2.0] (N1) and -6.8 [-11.2, -1.0] (N2), both resolved. The alarm hurts M3 more than M1, the opposite of question 3.
- **Normal setting (final models, all of January):** the alarm does not help on April reports whose API sequence never occurred in January either. Unseen malware: M1 -3.2 points, M3 -3.7 (N1); N2 is resolved worse for M3. Seen malware also goes down.

**Why it fails.** The novelty scores rank the unseen family only a little above benign overall. Mean AUC of family vs benign: M1 0.73 / 0.74 / 0.73 (N0 / N1 / N2), M3 0.60 / 0.64 / 0.61. But what matters is the far tail, the top 0.5% of benign. There, new benign software is as "unfamiliar" as the unseen malware. pAUC@1e-2 of the novelty scores is 0.01 to 0.22 (M1) and 0.01 to 0.03 (M3), close to chance (0.005). For comparison, the malware score itself reaches 0.06 to 0.60 on the same families. At 1% of benign, the novelty flag rate on the held-out family is 2 to 32% for M1 and 1 to 5% for M3, so for M3 the novelty score is almost no better than chance in the tail. With half the score budget gone, what remains is mostly loss.

**Written expectation vs result.**
- "N1 and N2 separate better than N0": true only for M3 with N1 (+4.4 AUC points on average, resolved, 3 of 3 seeds), and even there the gain does not reach the tail. For M1, N1 and N2 are not better than N0 on average (+0.7 and +0.0, not resolved). Dropper is resolved better for both distances (M1), and keylogger is resolved WORSE for N2 (M1).
- "Keylogger gains the most": no. Keylogger stays near the floor under every alarm (7 to 11% detection).
- "Whether the combined alarm wins is open": answered for this setup. It does not win, because the novelty half also catches new benign software, as feared.

## What was run

- **Models.** Job G's 42 leave-one-family-out models (7 families x M1 and M3 x seeds 0 to 2), retrained with `baseline/dr_train.py` unchanged, weights saved this time (kernel output). Plus the final M1 and M3 seeds 0 to 2 (`gs-fix-models`, not retrained).
- **Check H1 passed exactly:** every retrained model's April logits equal Job G's stored ones (largest difference 0.0 over all 42 models). The 6 final models also reproduce their stored logits exactly (0.0).
- **Internal vector h(x):** the input of `classifier_head[-1]` (`Linear(64, 1)`), i.e. the 64 values after the ReLU of the hidden head layer, the same layer for M1 and M3. Eval mode, standard first-512-token row, L2-normalised. Reference set R = the model's own January training reports (64,237 to 75,298 reports; no report of the held-out family, asserted).
- **Scores:** N1 = mean cosine distance to the 10 nearest in R (exact search); N2 = smaller of the two class-wise Mahalanobis distances with one pooled covariance + 1e-6 I; N0 = -|logit|.
- **Evaluation:** thresholds on the 8,003 April benign reports. Combined = logit above its 0.5% threshold OR novelty above its 0.5% threshold. The combined alarm's actual benign flag rate is 0.82 to 1.00% (M1) and 0.97 to 1.00% (M3). For M3 the two halves flag almost disjoint benign sets, so the rate is about 1%. Cluster bootstrap over `hash_apis` groups (1,000 resamples, numpy seed 0, all thresholds recomputed per resample, mean over 3 seeds); "resolved" = the 95% interval excludes 0.
- **Checks (all passed, `checks_novelty.json`):** H1; run records (0 held-out reports in training and in R, benign 24,668, R size = training rows, embedding size 64, the embedding pass gives the same logits as `predict`); finite arrays; my threshold rule equals `roc_summary`'s detection at 1%; lowest April AUC of any model 0.914 (guard 0.6). No STOP.txt exists.

## Limits

- 3 seeds per cell. A seed count of "3 up / 0 down" is the most it can show, and per-family intervals are wide (dropper has 252 April reports).
- Thresholds are set on April benign reports, as in all earlier April tables. A deployed system would set them on older benign data, and the benign drift would then hurt the novelty half even more.
- One layer (the 64-value head input), one k (10), one split of the budget (50/50), no tuning, all as pre-registered. A different representation could separate better, for example the Transformer token vectors before pooling, or a vector trained for this purpose (contrastive or with outlier exposure). This job does not test that.
- M1's head vector is sometimes exactly zero, when all ReLU units are off. That happens for 0 to 120 April reports per model (M3: none). As pre-registered, these get kNN distance 1, the most unfamiliar value. This can add benign false alarms for M1, which is part of why N1/N2 behave differently for M1 and M3.
- Both models were trained only on binary labels. Their internal vector is shaped to separate malware from benign, not to describe "what kind of report". That may be the real reason novelty on it is weak.

## Files

`NOTES.md` (pre-registration), `STATUS.md` (accounts, kernels, GPU time, queue rule), `novelty_tables.md`, `results.json`, `fig_detection.png` (held-out-family detection, score alone vs combined, per family, M1 and M3), `checks_novelty.json`, `scores_novelty.npz` (April logits and N0/N1/N2 of all 48 models; scores only). Code: `baseline/nv_train.py` (kernel driver), `baseline/nv_eval.py` (evaluation). Weights of the 42 LOFO models: output of the Kaggle kernels `msingh9365/nebula-nv-a` and `nebula-nv-b` (`weights/`), not in the repository. April opening of this job: 37.
