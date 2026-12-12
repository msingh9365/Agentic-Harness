# Chapter draft: Drift and malware families the model has never seen

*Draft for the thesis "Transformer and Deep Learning based Frameworks for
Malware Analysis". Every number below is copied from the result files of
Job G (`results/drift/`) and Job H (`results/novelty/`). No new run was made
for this chapter. Both jobs were pre-registered (`results/drift/NOTES.md`,
`results/novelty/NOTES.md`) before any training, and no April number was used
to choose a model or a setting.*

> **Short answer.** When a detector has never seen a malware family, it
> almost stops detecting that family. Normalised pAUC@1e-2 on the held-out
> family falls from 0.56 to 0.78 to **0.06 to 0.60**. Our attention model (M3)
> loses about 7 points less than the baseline (M1) on average, but it still
> loses about 41 points. Two simple fixes did not work. A small labelling
> budget (50 to 500 April reports) gives M1 about +2 points and M3 almost
> nothing, and nothing we could resolve on the unseen part of April. An
> "unfamiliar report" alarm does not help, and for M3 it makes things worse,
> because new benign software looks just as unfamiliar as new malware.

---

## 1. Why this chapter

Earlier chapters showed that both models score lower on April reports than on
January reports, and that much of this loss comes from April reports whose API
sequence never appeared in January (REPORT §10.6). Real endpoints meet new
malware all the time (the "far from a solved problem" motivation of this
thesis). This chapter asks three direct questions:

1. **Unseen family.** If one malware family is left out of training, how much
   detection on that family is lost? Does M3 lose less than M1?
2. **Labelling budget.** If an analyst labels a few new (April) reports and we
   fine-tune briefly, how much comes back? Does choosing "uncertain" reports
   beat choosing at random?
3. **Unfamiliar-report alarm.** Can we flag reports that are far from all
   training data, and so catch the unseen family another way?

## 2. Setup

**Data.** Speakeasy emulation reports (`dtrizna/quovadis-speakeasy`). Train on
January, test on April (17,402 reports, of which 8,003 benign). Seven malware
families: backdoor, coinminer, dropper, keylogger, ransomware, rat, trojan.

**Models.** Both use the corrected tokenizer `bpe50k_fix`.

- **M1** is the final v2-PE Nebula recipe (flatten head, lr 2e-3, 1 epoch).
- **M3** is the final ATT+bal recipe (attention pooling, balanced padding
  p = 0.5, k from 1 to 50, prepend / insert 50/50, lr 1e-3, 3 epochs).

**Metrics.** The main metric is normalised **pAUC@1e-2**, the area under the
ROC curve up to 1% false positives, scaled to 0 to 1. **Detection** is the
true positive rate at the 1% false-positive threshold set on April benign
reports. A difference is called **resolved** when its 95% cluster-bootstrap
interval excludes 0. The bootstrap resamples `hash_apis` groups (reports with
the same API sequence), 1,000 times, and recomputes thresholds each time.
"3 up / 0 down" counts seeds where the difference has that sign.

**Sanity check.** The leave-one-out code with nothing removed reproduces the
stored final April scores exactly (largest difference 0.0 for M1 and M3).
So a leave-one-out model differs from the final model only by the missing
family.

## 3. Experiment 1: leave one family out (Job G, Part 1)

**Method.** For each of the 7 families and each model we trained 3 seeds on all
of January except the malware of that family (all 24,668 benign reports kept).
That is 42 models. Each was scored once on April. The **gap** is the
leave-one-out model minus the final model (same seed index) on April reports of
the held-out family plus all April benign reports.

**Table 3.1. pAUC@1e-2 on the held-out family (mean of 3 seeds).**

| family | April reports | M1 seen | M1 unseen | M1 gap (pts) | M3 seen | M3 unseen | M3 gap (pts) |
|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 0.764 | 0.268 | -49.6 | 0.727 | 0.350 | -37.7 |
| coinminer | 1684 | 0.722 | 0.137 | -58.5 | 0.612 | 0.106 | -50.6 |
| dropper | 252 | 0.703 | 0.477 | -22.5 | 0.734 | 0.602 | -13.2 |
| keylogger | 1041 | 0.686 | 0.057 | -62.9 | 0.778 | 0.071 | -70.7 |
| ransomware | 2139 | 0.564 | 0.090 | -47.4 | 0.599 | 0.069 | -53.0 |
| rat | 1258 | 0.779 | 0.351 | -42.7 | 0.738 | 0.530 | -20.9 |
| trojan | 1085 | 0.755 | 0.236 | -51.9 | 0.747 | 0.365 | -38.2 |

All 14 gaps are resolved, and every seed goes down. In plain terms, a model
that never saw keylogger, coinminer or ransomware catches almost none of them
at a low false-alarm rate (pAUC 0.06 to 0.14). Keylogger detection at 1% FPR
falls from 0.84 to 0.07 (M1) and from 0.90 to 0.11 (M3).

**The model is not broken in general.** On the rest of April (other families
plus benign) the leave-one-out models stay at AUC 0.95 to 0.98, close to the
final models (`results/drift/lofo_tables.md`, last table). The loss is
specific to the family that was missing.

**Table 3.2. Does M3 lose less than M1? (M3 gap minus M1 gap, pAUC points; positive = M3 loses less)**

| family | difference [95% CI] | seeds | outcome |
|---|---|---|---|
| backdoor | +11.9 [-1.6, +27.0] | 3 up / 0 down | not resolved |
| coinminer | +7.9 [-7.4, +25.5] | 3 up / 0 down | not resolved |
| dropper | +9.3 [-1.0, +19.0] | 2 up / 1 down | not resolved |
| keylogger | -7.8 [-16.0, +12.4] | 0 up / 3 down | not resolved |
| ransomware | -5.6 [-11.1, -1.1] | 0 up / 3 down | **resolved, M3 loses more** |
| rat | +21.9 [+3.3, +32.0] | 3 up / 0 down | **resolved, M3 loses less** |
| trojan | +13.7 [+1.2, +26.6] | 3 up / 0 down | **resolved, M3 loses less** |
| **mean of 7** | **+7.3 [+2.1, +12.5]** | 3 up / 0 down | **resolved, M3 loses less** |

**What this means.** On average M3 holds up a little better on a new family,
by about 7 points, and all three seeds agree. But this is not a clean win. Only
rat and trojan are resolved in M3's favour, ransomware is resolved against it,
and M3 still loses about 41 points on average. Attention pooling with balanced
padding does not solve the unseen-family problem.

My written expectation was that keylogger and rat would lose the most. This was
half right. Keylogger lost the most, but rat did not (M3 keeps 0.53).

## 4. Experiment 2: a small labelling budget (Job G, Part 2)

**Method.** April was split into ADAPT (8,960 reports) and TEST (8,442 reports)
by group (split B1). We picked k = 50, 200 or 500 reports from ADAPT in three
ways: **random**, **uncertain** (closest to the base model's 1% threshold), and
**uncertain + diverse** (the same, at most one report per group). We then
fine-tuned the final model for 1 epoch at 1/10 of the original learning rate on
a random 20% of January plus the k reports, repeated about 1,500 / k times.
There were 5 seeds, so 100 fine-tunes in total.

A **control** (the same fine-tune with no April reports) is needed. Without it,
any gain could be "more training" and not "new labels". This turned out to
matter. The control alone raised M1 by +4.0 pAUC points over the base model
(resolved, 5 of 5 seeds). For M3 it was +1.3 (not resolved).

**TEST-unseen** is the part of TEST whose API sequence never occurred in
January (5,607 reports).

**Table 4.1. pAUC@1e-2, mean of 5 seeds (random choice shown; full table in `results/drift/labels_tables.md`).**

| model | base | control | random k=50 | random k=200 | random k=500 |
|---|---|---|---|---|---|
| M1, all TEST | 0.633 | 0.673 | 0.702 | 0.697 | 0.694 |
| M3, all TEST | 0.650 | 0.663 | 0.669 | 0.670 | 0.668 |
| M1, TEST-unseen | 0.623 | 0.657 | 0.678 | 0.675 | 0.667 |
| M3, TEST-unseen | 0.615 | 0.627 | 0.628 | 0.634 | 0.631 |

**Table 4.2. What the labels add on top of the control (pAUC points, random choice).**

| contrast | all TEST | TEST-unseen |
|---|---|---|
| M1 random k=50 minus control | **+2.85 [+0.57, +5.07]** | +2.02 [-0.57, +4.22] |
| M1 random k=200 minus control | **+2.45 [+0.84, +3.82]** | +1.77 [-0.45, +3.22] |
| M1 random k=500 minus control | **+2.12 [+0.30, +3.92]** | +0.97 [-1.69, +3.11] |
| M3 random k=50 minus control | +0.59 [-0.16, +1.51] | +0.11 [-0.69, +1.39] |
| M3 random k=200 minus control | **+0.66 [+0.13, +1.52]** | +0.70 [-0.05, +2.27] |
| M3 random k=500 minus control | **+0.51 [+0.04, +1.14]** | +0.40 [-0.23, +1.67] |

Bold = resolved.

**Findings.**

- **Labels help M1 a little and M3 hardly at all.** Over all strategies and k,
  M1 gains +1.9 to +2.9 points at random k = 50 and at k = 200 and 500 (6 of
  9 cells resolved). M3 gains -0.1 to +0.7 (3 of 9 resolved).
- **No gain is resolved on TEST-unseen.** None of the 18 contrasts with the
  control is resolved there. This is the part of April we most wanted to fix.
- **Choosing "uncertain" reports does not beat random.** No "smart minus
  random" contrast is resolved in favour of the smart choice. At k = 50 for
  M1, uncertain is resolved *worse* than random (-3.01 [-5.67, -0.91]). The
  reason is visible in the chosen sets: 70 to 90% of the uncertain reports are
  malware, and for M1 at k = 50 they come from only 16 groups on average. They
  teach the model little that is new. Taking one report per group spreads them
  over 50 to 500 groups, but this did not help either.
- **M3 vs M1 after fine-tuning** is not resolved at any point (M1 gains more).

My written expectation (labels help most on TEST-unseen; uncertain beats random
at small k) is **not supported**.

## 5. Experiment 3: an "unfamiliar report" alarm (Job H)

**Idea.** Experiment 1 showed that a model without a family mostly calls it
benign. So we also asked a second question: "is this report far from
everything the model saw in training?" If yes, raise an alarm even when the
malware score is low.

**Method.** We retrained Job G's 42 leave-one-out models, this time saving the
weights. All April scores matched Job G's exactly (largest difference 0.0).
For each report we took the model's internal 64-value vector (the input of the
last layer) and measured how far it is from the model's own January training
reports in two ways:

- **N1:** the mean cosine distance to the 10 nearest training reports.
- **N2:** the Mahalanobis distance to the benign and malware centres.
- **N0** is a control: "the score is close to the decision line".

The **combined alarm** fires when the score is above its 0.5% threshold OR the
novelty is above its 0.5% threshold (both thresholds set on April benign). So
the total false-alarm budget stays about 1%. We compare it with the score alone
at 1%.

**Table 5.1. Detection (%) of the held-out family, mean of 7 families, 3 seeds.**

| model | score alone @1% | combined N1 | N1 minus alone [CI] | combined N2 | N2 minus alone [CI] |
|---|---|---|---|---|---|
| M1 | 32.5 | 34.4 | +1.9 [-3.3, +5.0], not resolved | 31.7 | -0.7 [-5.9, +3.7], not resolved |
| M3 | 40.6 | 33.1 | **-7.4 [-12.5, -3.2], resolved worse** | 33.0 | **-7.5 [-12.5, -3.2], resolved worse** |

**Table 5.2. Per family, combined N1 minus score alone (detection points).**

| family | M1 | M3 |
|---|---|---|
| backdoor | -3.9 [-16.2, +0.7] | **-19.6 [-37.9, -5.0]** |
| coinminer | -0.6 [-12.5, +8.2] | -0.7 [-11.4, +2.9] |
| dropper | +2.8 [-3.2, +6.8] | -1.1 [-6.1, +0.8] |
| keylogger | +0.4 [-1.5, +1.7] | +0.1 [-4.1, +3.7] |
| ransomware | -0.3 [-7.8, +7.2] | -3.0 [-12.3, +0.9] |
| rat | +5.8 [-15.5, +21.9] | **-22.0 [-40.2, -0.8]** |
| trojan | +9.3 [-5.1, +17.6] | **-5.9 [-20.2, -0.4]** |

Bold = resolved (all bold cells are losses).

**Findings.**

- **No gain is resolved for any family, either model or either distance.** For
  M3 the alarm is resolved worse on backdoor, rat and trojan.
- **The families the model did see also lose:** -2.0 (M1, N1) to -3.2
  (M3, N2) points on average, all resolved. Half of the false-alarm budget
  goes to the novelty score, and it buys nothing back.
- **It hurts M3 more than M1.** M3 minus M1 on the gain is -9.4 [-14.2, -2.0]
  (N1) and -6.8 [-11.2, -1.0] (N2).
- **The normal setting (final models) does not help either.** On April malware
  whose API sequence never occurred in January, the alarm changes detection by
  -3.2 (M1) and -3.7 (M3) points with N1, and N2 is resolved worse for M3.

**Why it fails.** On the whole ROC curve the novelty score does rank the unseen
family a little above benign. The mean AUC of N1 is 0.74 for M1 and 0.64 for
M3. But an alarm at 0.5% false positives only uses the far tail. There, **new
benign software looks just as unfamiliar as new malware.** The pAUC@1e-2 of the
novelty scores is 0.01 to 0.22 for M1 and 0.01 to 0.03 for M3. Chance is
0.005. The malware score itself reaches 0.06 to 0.60 on the same families. So
for M3, the novelty half is close to random in the tail, and the alarm is
mostly loss.

One likely deeper reason is that both models were trained only on
malware-vs-benign labels. Their internal vector is shaped to separate those two
classes, not to describe "what kind of program this is".

## 6. Discussion

**What the three experiments say together.**

1. **The unseen family is the real weak point.** A model that is excellent on
   known families (AUC 0.94 to 0.99) can drop to near-zero detection at a low
   false-alarm rate on a family it never saw. This matches and sharpens the
   motivation of this thesis: behaviour-based detectors look strong on
   standard splits but are fragile under real drift.
2. **Architecture helps only a little.** M3 (attention pooling + balanced
   padding) loses about 7 points less than M1 on average. This is a real but
   small and uneven effect: it is better on rat and trojan and worse on
   ransomware.
3. **Cheap fixes do not close the gap.** Fine-tuning on a few labelled new
   reports gives about +2 points for M1 and almost nothing for M3. Smart
   selection is no better than random. A distance-based "unfamiliar" alarm on
   the model's own head vector fails at the low false-alarm rates that matter.

**Lessons for method design.**

- **Always use a "no new labels" control.** Without it, the +4 points from
  extra training alone would have been credited to the April labels.
- **"Uncertain" is badly defined under drift.** The January threshold sits far
  from where many April reports score. So the "uncertain" reports were mostly
  malware from a few groups.
- **Novelty must be judged in the tail.** An AUC of 0.6 to 0.7 looks
  promising, but pAUC@1e-2 near chance shows it is useless for an alarm at 1%
  false positives.

**What might work (not tested here).** A representation trained to describe
behaviour, not only the binary label, such as multi-class family training,
contrastive learning or outlier exposure. Token vectors before pooling instead
of the head vector. Thresholds and a labelling policy designed for drift, such
as one report per new group chosen by a better uncertainty measure.

## 7. Threats to validity

- **Few seeds.** There are 3 seeds per cell in Experiments 1 and 3, and 5 in
  Experiment 2. "3 up / 0 down" is the most a seed count can show, so the
  cluster intervals carry most of the weight.
- **Small families.** Dropper has only 252 April reports, so its intervals are
  wide.
- **Training noise in the gap.** The gap compares two separate trainings. The
  per-seed SD of the reference pAUC is 0.01 to 0.09.
- **Fixed recipes.** Recipes were fixed in advance and untuned. A different
  learning rate, epoch count, repeat factor, k for kNN, layer or budget split
  could change the size of the effects.
- **Thresholds on April benign.** This is done in every April table of this
  thesis. A deployed system would set thresholds on older benign data, and
  benign drift would then hurt the novelty alarm even more.
- **M1 zero vectors.** M1's head vector is exactly zero for 0 to 120 April
  reports per model (all ReLU units off). As pre-registered, these get the
  largest kNN distance. This can add benign false alarms for M1.
- **Reuse of TEST.** The B1 TEST half had been opened once before. Here it was
  opened a second time, for a different question, and no choice was made from
  it. April openings used: 35, 36 (Job G) and 37 (Job H).

## 8. Reproducibility

| item | where |
|---|---|
| pre-registration | `results/drift/NOTES.md`, `results/novelty/NOTES.md` |
| full tables | `results/drift/lofo_tables.md`, `results/drift/labels_tables.md`, `results/novelty/novelty_tables.md` |
| all numbers (JSON) | `results/drift/results_lofo.json`, `results/drift/results_labels.json`, `results/novelty/results.json` |
| checks (all passed) | `results/drift/checks_lofo.json`, `results/drift/checks_labels.json`, `results/novelty/checks_novelty.json` |
| figures | `results/drift/fig_labels_vs_k.png`, `results/novelty/fig_detection.png` |
| code | `baseline/dr_train.py`, `baseline/dr_eval1.py`, `baseline/dr_eval2.py`, `baseline/nv_train.py`, `baseline/nv_eval.py` |
| compute | Job G about 1.9 GPU-h, Job H about 1.8 GPU-h (Kaggle T4 x2) |
| LOFO weights | Kaggle kernel outputs `msingh9365/nebula-nv-a`, `nebula-nv-b` (not in the repo) |
