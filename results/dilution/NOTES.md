# NOTES: Job E, dilution attack on the windowed models (pre-registration)

Written and committed BEFORE any scoring. Branch `dilution-attack` = `gpu-r1-improve` (latest, d09e7b8) + this job. Nothing is trained. Scoring only, with the stored final models. Any change after this commit is written at the end under **Deviations**, with the reason, before the part it concerns is read.

## 1. Question

R1-b scores a report by the maximum window logit, so adding windows can never lower its score. R1-d scores by log-mean-exp (a soft maximum) over the windows: `lme = log(sum_j exp(z_j)) - log(n_w)`. Adding benign windows lowers `lme` by up to `log(n_w)` (at most about 4.2 at the 64-window cap). The R1-improve job never tested an attacker who adds harmless calls AFTER or BETWEEN the malicious ones. This job does. Question: can harmless calls added at the end or between the windows dilute R1-d, and is R1-d safe to adopt over R1-b?

## 2. Hard rules

- No Kaggle token is printed, logged or committed; datasets and kernels private. One account for this job: **`msingh9365`** (also recorded in `STATUS.md`). Queue rule: a kernel QUEUED > 60 min gets ONE exact copy on `manishsinghxdev`; the first to finish is kept, the other deleted; both recorded in STATUS.md.
- Run on CPU in this container if the estimate is under about 8 hours, else on a GPU kernel. **Estimate (measured):** the model scores 377 windows per second on the 4 CPU cores of this container. The job needs about 2.5 to 4 million windows per model and seed (section 5), 20 model-seeds of the two windowed models (R1-d, R1-b) plus 20 of M3 and M4: more than 40 hours on this CPU. **So a GPU kernel on `msingh9365`** (about 2 to 3 GPU-hours expected). Building the edit sets and counting windows (no scoring) runs on CPU here.
- No training. Stored final models only: R1-d (`gs-r1i-w/r1d`, 10 seeds), R1-b (`gs-r1-w/r1`, 10 seeds), M3 (`gs-fix-models/m3`) and M4 (`gs-fix-models/m4`), 10 seeds each, as in the earlier attack jobs.
- Edited reports exist in memory only; only scores are saved. No raw report is committed.
- April malware and benign are used only for this evaluation. No choice of any model depends on it; there is no selection step in this job. This evaluation is the only April opening of this job.
- No malware is run or modified. A failed check writes `STOP.txt`.

## 3. Edit sets (all 17,402 April reports; malware for detection, benign for the padded-benign false-alarm rate (FPR); the same edit on both)

Added calls come from the **benign padding pool of the R1 attacks**: the 3,161 benign reports of the group-split validation part with at least one call (`gs_attack.inputs`; never in the fold-9 training part). Two kinds of content, as in `make_pad.py`:
- **random:** every added call = a uniform pool report, then a uniform call of it (call-by-call, the sampler of `make_pad.plan_test_row`, a new random stream).
- **natural:** contiguous runs of benign calls (`make_pad.natural_draws`, the rule of the natural-order ablation): one uniform pool report, a run of consecutive calls of it; if the report is too short the rest comes from a further pool report.

The edit is built on the stored call pieces (`callstore.build_fast`: head, calls, tail; the tail piece stays at the end). Reports are cut at 32,768 tokens (64 windows) exactly as the R1 scorers do; a report without calls would stay unedited (none exists in April: 0 of 17,402).

**Streams** (numpy `default_rng`, April row index t = 0..17,401): random, append: `[6300, t, 0]`, 4,000 draws made once, and the first N are used for each N (so the sets for N = 200 .. 4,000 are nested); random, interleave: `[6300, t, 1]`; random, prepend part of set 3: `[6300, t, 2]`; random, append part of set 3: `[6300, t, 3]`. Natural: first number 6400 and `natural_draws(rng, k, pool_n)`: append N uses its own stream `[6400, t, 10 * (1 + index of N in 200, 500, 1000, 2000, 4000)]`, i.e. 10, 20, 30, 40, 50 (one call with k = N); interleave: stream 1, W0 consecutive calls with k = 100 from one generator, in order; set 3: streams 2 and 3 with k = 100 and k = 1,000. (The natural sets for different N are therefore independent draws, not nested.)

| set | name (random / natural) | edit |
|---|---|---|
| 0 | `unedited` | none (check: = stored April logits) |
| 1 | `app_rnd_N`, `app_nat_N`, N = 200, 500, 1000, 2000, 4000 | N benign calls appended after the last API call (before the tail piece) |
| 2 | `int_rnd`, `int_nat` | "Interleave windows": the original report has W0 = ceil(tokens / 512) windows (at most 64). For j = 1 .. W0-1 a block of **100 benign calls** (about 540 tokens, about one window) is put at the first call boundary at or after original token position 512 j (`cum >= 512 j`; a boundary past the last call = after the last call), and one more block after the last call. So every original window is followed by a benign block of about one window and the number of windows about doubles (cap 64). Blocks at the same boundary keep their order. |
| 3 | `pa_rnd`, `pa_nat` | 100 benign calls in front of the first call and 1,000 after the last call |
| 4 | `wb` (white-box greedy, section 6) | window-level greedy append, 3 seeds of R1-d and R1-b |

Sets 1 to 3: 14 edited sets in all (10 + 2 + 2) plus the unedited set, scored for 10 seeds of each of the four models. The tokens of every set are built once and scored by all seeds.

**Reported for sets 1 to 3 (sets.md, computed from token counts before and after, no model needed):** original tokens and windows; edited tokens and windows; windows added (mean, median); the number and share of reports that reach the 64-window cap (windows beyond it are cut and have no effect), and the share of reports whose added windows are cut at all; the benign share of tokens in the edited report; the share of reports whose first 512 tokens (M3 window) and first 4,096 tokens (M4 window) change.

## 4. Models, scores, measures

- **R1-d** (log-mean-exp of the window logits, tau = 1) and **R1-b** (maximum), windows of stride 512 from the start of the edited report, the last zero-padded, at most 64 (`baseline/r1.py`). **M3**: first 512 tokens (the first window). **M4**: the two-level model on the first 4,096 tokens. M3 and M4 scoring paths as in `baseline/gs_attack.py` (`load_scorer`).
- **M3 expectation to verify:** M3 reads only the first 512 tokens, so an edit after the last call does not change its score **if the report has at least 512 tokens before the edit point**. About 37% of April reports are shorter than that (mean 1,051 tokens, median 1,007), so for those the appended calls enter M3's first window. The check is made at the token level: the first 512 tokens of every edited report are compared with the unedited ones (`sets_meta.npz`, `sets.md`). M3 scores identical token windows once (inside a chunk of reports), so wherever the first 512 tokens are identical the M3 score is identical by construction; the assertion that matters is the token equality, which is reported per set. I report M3 for all reports, and also the share of reports whose first window changed.
- **Threshold:** each model's and seed's own clean 1% threshold (the unedited April benign logit at rank floor(0.01 n), flagged = strictly above, `padtest.thresholds`), fixed, never recomputed after the edit. Detection = share of April malware above it; padded-benign FPR = share of April benign above it after the same edit.
- **Measures per set, model and seed:** detection, padded-benign FPR, mean logit change of malware and of benign (edited minus unedited). **How far each model falls from its unedited detection** (points) in every set. For R1-d the logit change is split: with `n_o` and `n_e` the original and edited number of windows, **window-count term** = `-log(n_e / n_o)` and **content term** = (logit change) - (window-count term) = the change of `log(sum_j exp(z_j))`. Reported as means over malware and over benign, and the share of the mean change explained by the count term (ratio of means; "not defined" if the mean change is within 0.05 of 0). For R1-d the change of the maximum window logit is also reported.
- **Contrasts (points):** R1-d minus R1-b and R1-d minus M3 on every set, detection and padded-benign FPR; also R1-d minus M4 for reference. Cluster bootstrap exactly as in the earlier attack reports (`followups_ci.py`): cells = (hash_apis group, class) of the April reports (`twolevel_eval.april_meta`), resampled with replacement within class, **1,000 resamples, `numpy` seed 0**, one resample shared by every model, seed and set; in every resample the threshold of each model and seed is recomputed from the resampled unedited benign scores; the value is the mean over the 10 seeds; interval = 2.5 and 97.5 percentiles. The point values are asserted equal to the full-set values.
- **Checks (STOP.txt on failure):** (1) unedited scores reproduce the stored April logits of every model and seed (R1-d, R1-b, M3, M4: tolerance **1e-4** for the single-window scoring path; for the batched windowed path I use the same limit and report the largest difference; if a model needs a looser limit I write it as a deviation before reading any result); (2) edited token totals = original + added tokens, and the first `min(total, 32,768)` tokens equal an independent concatenation (`callstore.build_tokens`) for 200 random reports per set; (3) number of windows of every edited report = min(64, ceil(total / 512)); (4) the M3 check of the previous paragraph; (5) no model-seed with unedited April AUC < 0.6.

## 5. Scoring

Chunk by chunk (256 reports): build all 15 sets (the unedited one and the 14 edited ones) of every report, collect the 512-token windows of all sets, **score each distinct window once** (windows that are byte-identical in different sets of one report, e.g. the nested random appends and the unchanged original windows, share one forward pass; exact, not an approximation), put the logits back, pool by the model's rule. Several million windows per model and seed before this sharing (about 4 million), 17,402 reports; the exact number of distinct windows is written to `sets.md`. `baseline/dil_score.py`, one process per GPU, families r1d, r1, m3, m4.

## 6. Set 4: window-level greedy (adaptive, white-box)

- **Reports:** the 500 April malware reports of the earlier white-box attacks (`default_rng(31).choice(malware rows, 500)`, as `twolevel_attack.greedy`). **Models:** seeds 0, 1, 2 of R1-d and R1-b (white-box access to the model, as before). M3 and M4 are not attacked (they are not windowed).
- **Candidate pool at step s (s = 0 .. 31):** 200 candidate blocks, each a run of benign calls of the 3,161-report pool with **at least 512 tokens**: draw a pool report uniformly, a start call uniformly, take consecutive calls until the block reaches 512 tokens; if the report ends first, continue with a new uniform pool report and start. `default_rng(41 + s)` (one stream per step, the 200 blocks in order; the same 200 candidates for every attacked report and model of that step). So "about 512 tokens" = at least 512 and below 512 plus the length of one call.
- **Step:** every attacked report that is still flagged gets, appended at the end (before the tail piece, after everything chosen so far), the candidate that gives the lowest report logit of the model attacked. **At most 32 steps; a report stops when its best logit so far is at or below the model-seed's clean 1% threshold, or when its token count reaches the 32,768-token cap** (more windows are cut and could not change the score). The flag after step s is `best_s > threshold` with `best_s` the running minimum of the report logits over the steps (as in `twolevel_attack.greedy`; the greedy continues from the current list, not from the best one).
- **Reported:** share still flagged after every step (mean ± SD over the 3 seeds), per model; mean number of windows of the edited reports; **padded-benign FPR:** the lists chosen for malware report i after k = 8, 16 and 32 steps are appended to one random April benign report (`default_rng(32).choice(benign rows, 500)`), share above the threshold. Efficient scoring: windows that are completely before the append point cannot change and are scored once; for each candidate only the windows from the first changed one on are scored (exact).

## 7. Verdict rule (fixed now)

**R1-d is dilution-safe** only if both hold:
1. in every edit set 1 to 3 (all 14: random and natural; appends N = 200 .. 4,000, interleave, prepend + append) its detection is **not resolved below R1-b's by more than 5 points**: the cluster interval of R1-d minus R1-b detection (point values in points) does not lie entirely below -5 (i.e. its upper end is >= -5);
2. in set 4 after 32 steps, its share still flagged is **at least R1-b's minus 10 points** (mean over the 3 seeds; descriptive, 3 seeds).

Otherwise **not dilution-safe**: I say which sets break the rule and by how much (point value and interval). The M3 and M4 rows and the padded-benign FPR rows are reported, not used for the verdict. Either way I report how far every model falls from its unedited detection in every set. "Safe" here means "not shown to be worse than R1-b by more than the margin on these edits"; it is not a proof against other attacks.

## 8. Output (`results/dilution/`)

NOTES.md (this file, committed first), STATUS.md, `sets.md`, `attacks.md`, `greedy.md`, `contrasts.md`, `results.json`, score files `scores_<model>.npz` and `wb_*.npz` (scores only), `checks_*.json`, a figure `fig_detection_vs_N.png` (detection against N for the append sets: R1-d, R1-b, M3, M4, random and natural), README.md (plain-English summary first; then tables; then limits).

## 9. Limits known now

- One pool, one draw per report and set, one April. The attack content is benign calls from held-out January reports; a smarter attacker could choose calls that lower the window logits more (set 4 does this for the append case with 3 seeds only).
- The R1 windows are aligned to the start of the report; an attacker who can change where the malicious calls fall in the window grid is not covered beyond the interleave set.
- April reports are short (mean 2.7 windows; 0 reach the cap before the edit), so the cap rarely helps R1-d.
- M3 is not independent of an appended edit for the 37% of reports shorter than 512 tokens (section 4).

## Deviations
Specification refinements made BEFORE any model was scored (the code was tested on 40 reports on CPU and the edit builder was checked against `callstore.build_tokens` for 3,000 (set, report) pairs without any model):
1. M3 and M4 are the final models of `gs-fix-models` (corrected tokenizer, the ones of the R1 and R1-improve reports: unedited detection at the clean 1% threshold 79.0% and 77.9%), not `gs-final-models` (old tokenizer), which I first wrote by mistake in section 2.
2. The natural-order streams of the append sets are one stream per N (section 3 now says so) instead of one shared stream.
3. M3 equality wording (section 4): equality of M3 scores wherever the first window is unchanged holds by construction (identical windows are scored once); the check is on the tokens.
4. The windowed models are run with `baseline/dil_score.py`, the white-box with `baseline/dil_wb.py`; both reproduce the stored unedited April logits on the 40-report smoke test (difference at most 2.4e-6).
5. **POST-HOC analysis, added after the pre-registered results were read** (so it is not part of the verdict): `baseline/dil_subset.py` / `subset_long_reports.md`: detection restricted to the malware reports that have more than 512 tokens in front of the append point (69.6% of the malware), where the first window is not touched by an edit after the last call, to separate the effect of the number of windows from the effect of filling the last, partly empty window. Same thresholds (the unchanged full-set clean 1% thresholds), same bootstrap draws. It changes no number of the pre-registered tables.
6. Queue rule: `nebula-dil-wb` queued about 1 h 26 min; one copy on `manishsinghxdev` was made (see STATUS.md); the original finished first and was kept, the copy and the dataset made for it were deleted; the copy's outputs were byte-identical to the original's.
