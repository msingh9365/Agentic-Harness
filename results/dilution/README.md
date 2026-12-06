# Dilution attack on the windowed models (Job E)

## Summary in plain English

**The question.** R1-b scores a report by its highest window score, so adding harmless windows can never lower that maximum. R1-d scores by a soft maximum (an average in exp-space), so harmless windows added after or between the malicious ones can pull its score down by up to log(number of windows), at most about 4.2 logits at the 64-window cap. Before R1-d replaces R1-b, I tested exactly this on all 17,402 April reports with the stored final models (no training): 10 seeds each of R1-d, R1-b, M3 and M4.

**What I did to the reports.** In memory only, I added harmless calls from the benign padding pool (random calls, and natural runs of calls): 200 to 4,000 calls after the last call; 100 calls after every original window ("interleave"); 100 in front plus 1,000 behind; and a white-box greedy attacker who appends whole benign windows, up to 32 times, choosing the best of 200 candidates each time.

**Answer 1: can harmless calls dilute R1-d? Yes, a little, and it grows with the number of calls, but it is not the main effect.**
- Most of the loss of every windowed model comes from one thing: the last original window is usually only partly filled, and adding calls fills it with benign content. R1-b cannot be diluted by the count of windows at all, yet it falls from 73.6% to about 54% detection as soon as 200 calls are appended, and then stays flat. R1-d falls from 77.7% to 59.3% at 200 calls, and then slowly to 54.2% at 4,000 random calls (55.4% for natural runs). The part that belongs to the window count (R1-d only) grows from 17% of the average logit change of malware at 200 calls to 52% at 4,000 calls (about -3.1 of -5.9 logits).
- On the reports where the first window is not touched (post-hoc, 70% of the malware), R1-b stays at 71.2 to 73.5% while R1-d goes from 73.3% down to 68.2% (random 4,000) and 68.9% (natural 4,000). So pure dilution costs R1-d about 4 to 5 points at 4,000 calls. The greedy attacker shows the same: after the first appended window both models fall (R1-d 75.3 to 49.1%, R1-b 71.5 to 44.3%); then R1-b stays at 44.3% by construction, while R1-d slowly loses 4.6 more points over the next 31 steps (44.5% after 32 steps).
- In this April data no report gets near the 64-window cap (the most windows of any report after 4,000 calls is 59; reports have 2.7 windows on average), so the worst case of -4.2 logits is not reached. Even at 4,000 calls the count term is -3.1 logits on average.

**Answer 2: is R1-d safe to adopt over R1-b? By the rule I fixed before scoring: yes.**
- In none of the 14 edit sets is R1-d resolved more than 5 points below R1-b (the interval of R1-d minus R1-b never lies entirely below -5; the worst set is natural 4,000: -2.0 points, interval [-8.0, +7.1]). After 32 greedy steps R1-d keeps 44.5% flagged against 44.3% for R1-b (3 seeds, rule: not more than 10 points lower).
- R1-d is better than R1-b on the small appended edits (+5.6 [+0.2, +15.0] at 200 random calls; resolved) and has fewer false alarms when benign reports are padded: after 4,000 natural calls R1-b raises 7.1% false alarms and R1-d 1.8% (difference -5.3 points, resolved).
- But the advantage over R1-b shrinks as more calls are appended (+5.6, +4.4, +3.4, +1.7, +0.1 for random 200 to 4,000; -2.0 for natural 4,000), and the post-hoc view on long reports shows R1-d resolved about 4.6 points below R1-b at 4,000 natural calls ([-8.4, -1.0]). **I would adopt R1-d, but not claim it is dilution-proof:** it is not worse than R1-b by the margin I set, it loses a bit more with more appended calls, and 4,000 calls is the largest test.
- **Neither windowed model beats M3 under append.** M3 reads only the first 512 tokens, so appended calls change its input only for the 37% of reports shorter than 512 tokens: it falls from 79.0% to 67.9% and stays flat. R1-d is 8.5 to 13.8 points below M3 on every append and interleave set (resolved, 0 of 10 seeds above). R1-d wins only where M3 is blind: 100 calls in front and 1,000 behind (+51.4 and +41.2 points, resolved). M3's weak spot is still prepending; the windowed models' weak spot is the same-size loss on every edit that touches the last window.
- **M4 (first 4,096 tokens) is destroyed by appending**: 3.6 to 13.9% detection (from 77.9%), because 99.9% of the reports are shorter than 4,096 tokens and the appended calls fill its whole window.

## What the numbers are

Detection = share of the 9,399 April malware reports above each model-seed's clean 1% threshold (fixed, from the unedited April benign scores). Padded-benign false-alarm rate (FPR) = share of the 8,003 benign reports above the same threshold after the same edit. Mean ± SD over 10 seeds. Contrasts: cluster bootstrap (groups = hash_apis, 2,509 groups; 1,000 resamples, numpy seed 0; thresholds recomputed on every resample), points of detection. Full tables: `attacks.md`, `contrasts.md`, `greedy.md`, `sets.md`; every number: `results.json`.

### Detection at the clean 1% threshold (%)

| set | R1-d | R1-b | M3 | M4 |
|---|---|---|---|---|
| unedited | 77.7 ± 1.4 | 73.6 ± 1.5 | 79.0 ± 1.9 | 77.9 ± 1.7 |
| append 200 random | 59.3 ± 4.1 | 53.8 ± 3.2 | 67.9 ± 2.4 | 5.9 ± 6.6 |
| append 500 random | 58.2 ± 4.4 | 53.8 ± 3.3 | 67.9 ± 2.4 | 3.6 ± 4.9 |
| append 1,000 random | 57.2 ± 4.1 | 53.9 ± 3.3 | 67.9 ± 2.4 | 3.6 ± 4.9 |
| append 2,000 random | 55.6 ± 4.4 | 53.9 ± 3.4 | 67.9 ± 2.4 | 3.6 ± 4.9 |
| append 4,000 random | 54.2 ± 4.5 | 54.1 ± 3.6 | 67.9 ± 2.4 | 3.6 ± 4.9 |
| append 200 natural | 60.1 ± 4.0 | 54.7 ± 3.0 | 68.5 ± 2.4 | 13.9 ± 6.8 |
| append 500 natural | 59.0 ± 4.3 | 54.9 ± 3.1 | 67.9 ± 2.3 | 7.5 ± 5.5 |
| append 1,000 natural | 58.2 ± 4.1 | 55.2 ± 3.1 | 67.9 ± 2.3 | 7.2 ± 5.4 |
| append 2,000 natural | 56.9 ± 4.4 | 56.1 ± 3.5 | 67.9 ± 2.2 | 7.3 ± 5.4 |
| append 4,000 natural | 55.4 ± 4.6 | 57.4 ± 4.1 | 67.9 ± 2.3 | 7.2 ± 5.4 |
| interleave random | 59.5 ± 4.3 | 54.0 ± 3.4 | 68.0 ± 2.4 | 6.1 ± 4.3 |
| interleave natural | 59.5 ± 4.2 | 54.2 ± 2.8 | 69.7 ± 2.7 | 13.6 ± 5.0 |
| 100 in front + 1,000 behind, random | 57.9 ± 4.4 | 55.5 ± 3.2 | 6.5 ± 1.2 | 4.7 ± 5.3 |
| 100 in front + 1,000 behind, natural | 57.9 ± 4.5 | 56.1 ± 3.4 | 16.7 ± 2.7 | 8.3 ± 5.3 |

![detection against N](fig_detection_vs_N.png)

### R1-d minus R1-b: the verdict rule (detection, points; 95% cluster interval; rule: the interval must not lie entirely below -5)

| set | difference [interval] | seeds up / down | padded-benign FPR difference |
|---|---|---|---|
| unedited | +4.1 [-0.7, +10.1] | 10 / 0 | +0.01 |
| append 200 / 500 / 1,000 / 2,000 / 4,000 random | +5.6 [+0.2, +15.0] / +4.4 [-1.1, +13.8] / +3.4 [-2.4, +12.7] / +1.7 [-4.2, +11.3] / +0.1 [-6.1, +9.3] | 10/0, 9/1, 9/1, 6/4, 6/4 | -0.16, -0.28, -0.48, -0.72, -1.07 (resolved lower) |
| append 200 / 500 / 1,000 / 2,000 / 4,000 natural | +5.4 [+0.1, +14.5] / +4.1 [-1.4, +13.4] / +2.9 [-2.8, +12.1] / +0.9 [-5.1, +10.2] / -2.0 [-8.0, +7.1] | 10/0, 9/1, 9/1, 6/4, 3/7 | -0.24, -0.69, -1.35, -2.63, -5.28 (resolved lower) |
| interleave random / natural | +5.5 [-0.1, +15.0] / +5.3 [-0.2, +15.0] | 9/1, 9/1 | -0.13, -0.27 |
| 100 + 1,000, random / natural | +2.3 [-4.0, +11.6] / +1.8 [-3.8, +10.3] | 7/3, 7/3 | -0.45, -1.39 |

**Verdict: dilution-safe by the pre-registered rule** (part 1: no set breaks it; part 2: greedy, 44.5% against 44.3%, met).

### R1-d minus M3 (detection, points)

Append and interleave sets: -8.5 to -13.8, all resolved, 0 of 10 seeds above (for example -13.8 [-20.4, -8.0] at 4,000 random calls). Prepend + append: +51.4 [+37.6, +63.3] (random) and +41.2 [+28.7, +51.6] (natural). R1-d minus M4: +46 to +55 on every append, interleave and prepend + append set (resolved). Unedited: -1.3 [-8.2, +5.7] (M3) and -0.2 [-5.3, +3.9] (M4), not resolved.

### Padded-benign false-alarm rate (%)

| set | R1-d | R1-b | M3 | M4 |
|---|---|---|---|---|
| unedited | 1.00 | 0.98 | 1.00 | 1.00 |
| append 200 / 4,000 random | 0.55 / 0.23 | 0.71 / 1.30 | 0.59 / 0.59 | 0.00 / 0.00 |
| append 200 / 4,000 natural | 0.82 / 1.82 | 1.06 / 7.10 | 0.83 / 0.56 | 0.27 / 0.01 |
| 100 + 1,000 random / natural | 0.39 / 1.05 | 0.84 / 2.44 | 0.28 / 3.33 | 0.00 / 0.01 |

No model has more false alarms than the 1% it is set to except R1-b under long natural appends (7.1%) and M3 under natural prepend + append (3.3%).

### How far each model falls from its unedited detection (points)

R1-d: -17.6 to -23.5 on every set (worst random 4,000, -23.5 [-35.6, -14.4]). R1-b: -16.2 to -19.8 (it stops falling after the first append). M3: -9.4 to -11.2 on append and interleave, -72.5 and -62.3 on prepend + append. M4: -64 to -74 on every edited set. Intervals in `attacks.md`.

### Where the R1-d score change comes from (malware, mean over reports and seeds; `attacks.md`)

| set | windows after | total change | window-count term | content term | share count | change of the max window |
|---|---|---|---|---|---|---|
| append 200 random | 5.1 | -4.24 | -0.74 | -3.51 | 17% | -3.53 |
| append 1,000 random | 14.8 | -5.12 | -1.85 | -3.27 | 36% | -3.33 |
| append 4,000 random | 50.9 | -5.90 | -3.09 | -2.81 | 52% | -2.91 |
| append 4,000 natural | 46.0 | -5.26 | -2.99 | -2.28 | 57% | -2.38 |

The content term is mostly the change of the highest window (the last original window changes when benign tokens fill it). For benign reports the total change is small (between -1.7 and +1.8) and the shares are not informative.

### White-box greedy attack on whole benign windows (500 malware reports, 3 seeds; `greedy.md`)

| step | R1-d flagged (%) | R1-b flagged (%) |
|---|---|---|
| 0 (unedited) | 75.3 ± 0.1 | 71.5 ± 1.2 |
| 1 | 49.1 ± 2.7 | 44.3 ± 2.1 |
| 8 | 47.3 ± 3.9 | 44.3 ± 2.1 |
| 16 | 46.1 ± 4.5 | 44.3 ± 2.1 |
| 32 | 44.5 ± 3.2 | 44.3 ± 2.1 |

R1-d minus R1-b after 32 steps: +0.1 points (interval [-6.1, +8.9], descriptive, 3 seeds). No report reaches the cap. Padded-benign false alarms after 32 chosen blocks: R1-d 0.0% in all seeds, R1-b 0.2 to 0.4%.

### Post-hoc: only reports whose first window is untouched (`subset_long_reports.md`; added after the results above were read; not part of the verdict)

| set | R1-d | R1-b | M3 | R1-d minus R1-b |
|---|---|---|---|---|
| unedited | 81.7 | 79.3 | 79.9 | +2.4 [-1.5, +8.2] |
| append 200 random | 73.3 | 71.2 | 79.9 | +2.1 [+0.2, +5.6] |
| append 1,000 random | 71.4 | 71.3 | 79.9 | +0.1 [-2.3, +3.3] |
| append 4,000 random | 68.2 | 71.5 | 79.9 | -3.3 [-6.8, +0.1] |
| append 4,000 natural | 68.9 | 73.5 | 79.9 | -4.6 [-8.4, -1.0] |

On these 6,540 malware reports the loss of R1-d is 13.5 points at 4,000 random calls (81.7 to 68.2) against 7.8 for R1-b, and M3 does not move.

### The edit sets (`sets.md`)

Mean windows added by the append sets: 2.3, 6.0, 12.0, 24.0, 48.1 (random, N = 200 to 4,000) and 2.1, 5.3, 10.7, 21.5, 43.2 (natural). **No report reaches the 64-window cap in any set** (the largest edited report has 59 windows), and none has windows cut. The interleave sets add about 3 windows on average (the reports have 2.7 windows). The benign share of the tokens is 62% at 200 calls and 96% at 4,000 calls. The first 512 tokens (M3 window) change for 36.6% of the reports in the append and interleave sets and for all reports in the prepend sets; the first 4,096 tokens (M4 window) change for 99.9% to 100%.

### Checks

Unedited scores = stored April logits (R1-d 3.8e-6, R1-b 5.7e-6, M3 0, M4 1.9e-6; limit 1e-4); edited token totals = original + added tokens (3,000 (set, report) pairs against the canonical `callstore.build_tokens`: 0 mismatches; kernel totals = local totals for every model); window counts = min(64, ceil(tokens / 512)) for every edited report, never above 64; M3 scores are identical wherever its first 512 tokens are unchanged (max difference 0.0, by construction since identical windows are scored once; the token equality is the real check); lowest unedited April AUC over all model-seeds 0.913; greedy: incremental score = full scoring of the edited report (max difference 3.8e-6) and unedited = stored logits (3.8e-6); `STOP.txt` does not exist (`checks_*.json`).

## Limits

- **One kind of dilution content.** The added calls are benign calls from held-out January reports (a pool of 3,161 benign reports), random or in natural runs, one draw per report. An attacker who chooses the calls to push the window logits down further is only covered by the greedy set (3 seeds, whole windows, 32 steps, 200 candidates).
- **April reports are short** (mean 2.7 windows, none above 10), so the cap of 64 windows is never reached (the largest edited report has 59 windows) and the largest test (4,000 calls) adds about 48 windows on average. The worst case log(64) = 4.2 logits was not tested; the observed count term is up to -3.1. Longer test reports might show a different picture.
- **The verdict depends on R1-b being hurt as well.** Most of the fall of R1-b comes from the last window being refilled, not from the count of windows. "Not worse than R1-b by 5 points" is not "robust": both windowed models lose about 20 points on append edits while M3 loses 11.
- **The 5-point margin is wide for single intervals** (the intervals of R1-d minus R1-b are 9 to 16 points wide, because R1-b and R1-d differ little and seeds vary). A smaller true difference would not be detected; the natural 4,000 set has a lower end of -8.0. The post-hoc subset shows a resolved -4.6 for R1-d against R1-b at 4,000 natural calls. The trend over N suggests the gap would grow with more calls.
- Interleave blocks are 100 calls (about one window of 540 tokens), placed at the first call boundary at or after each original window start; the windows of the edited report do not line up exactly with the original ones.
- The greedy attack stops a report at the clean threshold and uses the running minimum; it only appends. Prepending and inserting are covered by the earlier jobs (R1-d: LightGBM-50 prepend 69.6% and the 50-step prepend greedy, 50.3 ± 8.2%).
- M3 is not independent of an appended edit (37% of the reports are shorter than 512 tokens), as stated in `NOTES.md`; M4 reads 4,096 tokens and sees the appended calls for almost every report.
- One April, one pool, 10 seeds of models trained once; the post-hoc table was added after the results were read.

## Accounts and deviations

Both kernels ran on `msingh9365` (private). The white-box kernel was queued 1 h 26 min; one copy was run on `manishsinghxdev` (queue rule), finished later than the original, and was deleted with the dataset made for it; its outputs were identical to the original's. See `STATUS.md` and the Deviations of `NOTES.md` (specification refinements made before scoring, and the post-hoc subset analysis).

## Files

`NOTES.md` (pre-registration, committed first), `STATUS.md`, `sets.md`, `sets_stats.json`, `sets_meta.npz` (token counts per set and report, no tokens), `attacks.md`, `contrasts.md`, `greedy.md`, `results.json`, `fig_detection_vs_N.png`, `subset_long_reports.md` / `.json` (post-hoc), `scores_<model>.npz` (report logits for every set, seed and report; `scores_r1d.npz` also the maximum window logit), `wb_<model>_seed<k>.npz` (greedy), `checks_sets.json`, `checks_score_<model>.json`, `checks_eval.json`, `logs/`. Code: `baseline/dilution.py`, `dil_sets.py`, `dil_inputs.py`, `dil_score.py`, `dil_wb.py`, `dil_eval.py`, `dil_report_sets.py`, `dil_fig.py`, `dil_subset.py`.
