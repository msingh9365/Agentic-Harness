# M3-T (Job D): M3 on a timeline input (events attached to calls) and with three extra fields — PRE-REGISTRATION

Written and committed BEFORE the first training run. Branch `gpu-timeline-model` = `nebula-baseline` + `cpu-timeline-graph` + `gpu-ablations` + `gpu-r1-improve` + `cpu-order-tests` (merged without conflicts). Deviations are written at the end, with the reason, before the part they concern is read.

## 0. Question, in plain words

Nebula writes registry, network and file events as separate blocks in front of the API calls, detached from the call that caused them. Job C (`results/timeline_graph/`) showed that 95.9% of file / registry / process events can be matched to their call (not network traffic), that `ReadFile` / `WriteFile` / `MoveFile` / `RegSetValue` carry only a handle, and that three dropped fields lean to malware (`dropped_files` 0.7% benign / 15.7% malware, `file_access.data` 0.4% / 15.8%, `process_events` 0.2% / 6.9%). An add-only attacker cannot remove such evidence. **Does a timeline input (T1), and does the same input plus the three fields (T2), change clean accuracy, unseen-behaviour accuracy or robustness of M3? And does the model lean on the fields as a shortcut?**

## 1. Hard rules (as in the brief)

- Kaggle tokens never printed, logged or committed; datasets and kernels private. **One Kaggle account for the job: `msingh9365`** (it holds `gs-fix-inputs`, `nebula-groupsplit`, `es-folds`, the final M3 weights `abl-m3`, the ranking `abl-new-w`); its record is in `STATUS.md`. Queue rule: a kernel QUEUED > 60 min may get ONE exact copy on `manishsinghxdev` (data and weights republished there first if needed); the first to finish is kept, the other deleted; both recorded.
- Edited / padded reports exist only in memory; scores are saved, never edited reports. Raw reports are not committed (read from the public dataset `dmitrijstrizna/quo-vadis-malware-emulation`, local copy in the scratch area). The representations are published as PRIVATE Kaggle datasets (token arrays, not raw reports).
- **No April number is used for any choice.** The selection uses January validation only. The April representation (token arrays of the 17,402 April reports) is built only AFTER `choice.json` is committed; April is scored once, at the end, for the chosen cells only.
- No malware is run or modified. The authors' package is changed only through `patches/`. A failed check writes `STOP.txt` and stops that part.

## 2. Representations (built from the raw reports; code `baseline/tm_build.py`)

All three use the corrected tokenizer `bpe50k_fix` (SentencePiece model and vocabulary of `variants/bpe50k_fix`, unchanged), the cleaning of `JSONTokenizerBPE.clear_json_event`, the 12 stop words of Nebula, and are stored as call-token stores (`baseline/callstore.py`: head piece, one piece per call, tail piece), so that the balanced padding and every attack edit calls in memory exactly as for M3.

**R0 (reference).** The Nebula-filtered report, produced by Nebula's own `filter_and_normalize_report` on the raw entry points. **Check (STOP if it fails): the builder with all options off reproduces the tokens of the existing call store (`gs-fix-inputs/all.npz`) token for token for 500 random January reports (numpy seed 21).**

**T1 (timeline).** Per entry point, in call order, the events are matched to calls with the rules of Job C (`baseline/tg_families.py`: the n-th event of a group is matched to the n-th call of its API family, per entry point; groups: file open/create, read, write, delete, move, copy; registry open/create, set, query, delete; network traffic (matched to NET_TRAFFIC calls), network dns; process create, mem_alloc). A matched event is attached to its call as a key `evt` placed last in the call record:

    {'api_name': 'kernel32.CreateFileW', 'args': [...], 'ret_val': '0x...', 'evt': {'event': 'create', 'path': '<drive>\\windows\\temp\\golfinfo.ini'}}

`evt` content: file events `{'event', 'path'}` and for read / write also `'size'` (`buffer` and `data` are dropped); registry `{'event', 'path'}` (the full key); process create `{'event': 'create', 'cmd': <command line>}`; process mem_alloc `{'event', 'size'}`; network traffic `{'event': 'traffic', 'server', 'port'}`; dns `{'event': 'dns', 'query'}`. **Unmatched events stay in the front blocks exactly as in R0** (`file_access`, `registry_access`, `network_events.traffic`, built by Nebula's own function from the entry points with the matched events removed; the `network_events.traffic` limit of 256 applies after the removal). Nothing else changes (the `args` normalisation, the key order of the front blocks, the API list and its order are those of R0).

**Normalisation of every attached string** (`evt` strings and the T2 block): paths and command lines go through Nebula's `normalizeStringPath` (lower case, `<drive>`, `<net>`, `<user>`, environment variables) then `normalizeStringHash`, `normalizeStringIP`, `normalizeStringDomain`; registry keys and server names go through `normalizeStringHash`, `normalizeStringIP`, `normalizeStringDomain` (the path function is not used for registry keys, as Nebula does not use it for registry keys in R0). `file_access.data` is cut to 32 characters and not normalised.

**T2 (timeline + fields).** T1 plus three keys inserted directly before `apis` (after the R0 front blocks), in this order, each a list of at most the first 8 items of the report (all entry points concatenated in order; a field that is empty gives no key):

    'dropped_files': [{'path': <normalised path>, 'size': <int>}, ...]
    'process_events': [{'event': 'create', 'path': <normalised path>, 'cmd': <normalised command line>}, {'event': 'mem_alloc'}, ...]   (keys present only if the event has them and they are non-empty)
    'file_data': ['<first 32 characters of the data of a file_access event>', ...]

The cap of 8 items per field protects the 512-token window and was chosen BEFORE any token statistics were computed. Padding never changes this block (it edits calls only).

**Reported (`representation.md`):** median tokens per call for R0, T1, T2 (all January calls); the share of the 512-token window taken by the part in front of the API calls (head piece length / 512, capped at 1; mean and median over reports, and over reports that have the fields); the share of reports whose first 512 tokens contain fewer calls than in R0; 3 short examples (a call with an attached event, a T2 block, a registry call). Check: T1 attaches exactly the events that Job C counted as matched for the same report (`e_matched` of the Job C pass, 500 random reports), and the API-name sequence of T1 and T2 equals that of R0.

## 3. Padding (training and attacks)

Exactly the balanced padding of M3: p 0.5, k ~ U{1..50}, insert / prepend 50/50, replace, stream 7000, pool = the benign reports with >= 1 call of the fold's TRAINING part (fold 9: 21,507). Padding calls are taken from the store of the SAME representation: a pool call that has an event carries it (it is part of the call piece). Padding never adds to or edits the front block of T2 (an add-only attacker cannot remove or edit what the program dropped or started; adding fields is covered by the field attack (b) of section 6).

## 4. Selection (January only; `baseline/tm_train.py`)

Model and recipe of M3 (attention pooling, AdamW wd 1e-2, clip 0.5, dropout 0.3, batch 96, constant lr, first 512 tokens, authors' trainer, `baseline/r1i.py: train_m3_init` copied with the learning rate as a parameter). **Cells:** T1 and T2, each with lr in {5e-4, 1e-3}, epochs 1-3 (one 3-epoch run per seed, evaluated after every epoch), seeds 0, 1, 2, on grouped January **fold 9** (66,580 / 8,718) and **fold 4** (67,831 / 7,467) (the split code of `baseline/groupsplit.py`; the fold-4 files of `es-folds`). **Reference R0:** the same code with the R0 store, lr 1e-3, seeds 0-2, both folds; fold 9 = the stored runs of `results/groupsplit/r1_improve/runs_fold9/m3init` (same code path, same seeds; the kernel also re-trains fold 9 as a determinism check and the two must agree), fold 4 trained now. Logged per epoch (validation only, no April): pAUC@1e-2 (normalised), AUC, TPR@1e-2, BCE, R20 and R100 (the fixed validation robustness sets of `baseline/r1.py`: validation malware with 20 / 100 pool calls prepended, `default_rng([8200, row])`, pool = the fold's training pool, calls taken in the SAME representation; threshold = the validation 1% threshold).

**Rule (fixed now).** R0's reference values = lr 1e-3, **epoch 3** (the M3 recipe), mean over seeds 0-2, per fold. A cell (representation, lr, epoch) is **eligible** if no seed has validation AUC < 0.6 in that cell on either fold AND, on BOTH folds, mean R20 >= R0's mean R20 - 0.02 AND mean R100 >= R0's mean R100 - 0.02. For each of T1 and T2 the choice = the eligible cell with the highest validation pAUC@1e-2 averaged over the two fold means (ties: fewer epochs, then the higher lr). If no cell of a representation is eligible, that is reported and its final step is NOT run. No cell is added, dropped or retuned after the first training run. `choice.json` is committed before any April array exists.

## 5. Final (each chosen representation)

10 seeds (0-9), all 75,298 January reports (padding pool = the 21,507 benign reports of the fold-9 training part, as the final M3), the chosen lr and epoch, weights after that epoch only (`baseline/gs_2x2.py` cells `t1`, `t2` through `baseline/v2pe.py`, the recipe of the final M3). The April token arrays (`x_test`, call store rows of the 17,402 April reports) are built after `choice.json` is committed. **The comparison model M3 is the existing final M3 (not retrained; lr 1e-3, 3 epochs, R0)**; if a chosen T cell has another lr or epoch, the contrast mixes representation and training budget, and the README says so.

## 6. April evaluation (ONE opening, after all training; chosen cells only)

For T1, T2 (as chosen) and the stored M3 (10 seeds each):
- **Clean:** pAUC@1e-2 (normalised, logits; primary), TPR@1e-3, TPR@1e-2, AUC, F1 at logit 0, detection at the clean 1% threshold (= TPR@1e-2), per family, seen / unseen pAUC (hash_apis in / not in all of January, as `baseline/gs_seen_unseen.py`).
- **Attacks at the clean 1% threshold** (each model's and seed's own threshold on its unedited April benign scores): `random_20_prepend`, `random_50_prepend`, `random_100_prepend`, `random_200_insert`, `lgbm_50_prepend` (the same ranked API-name list `ranking_gs.json`; the representative call of each name taken from the store of this representation), `natural_50_prepend`, `natural_50_insert` (natural-order padding: contiguous runs of calls of a benign report, `make_pad.plan_test_row_natural`), and the **white-box greedy** attack (500 malware reports, 200 candidates per step, prepend, 50 steps, seeds 0-2, `baseline/tm_wb.py`; the same attack is run for the final M3, seeds 0-2, so that all three share one code path). **Padded-benign FPR** for every set. The attack scores of M3 for the seven sets are the stored ones (`results/groupsplit/ablations/scores/scores_m3.npz`); the white-box of M3 is re-run.
- **T2 only, field attacks:** (a) **remove the front block at test time**: the T2 model scores the T1 token rows of the April reports (T1 = T2 without the block): detection of malware at the T2 model's clean 1% threshold, and the benign false-alarm rate at that threshold; (b) **add a benign-looking entry to benign reports**: to every April benign report one item is appended to the block, taken at random (numpy seed 31, one draw per report) from the pooled items of the benign January reports that have that field: (b1) a `dropped_files` item, (b2) a `process_events` item, (b3) a `file_data` item, (b4) b1 + b2; benign false-alarm rate at the clean 1% threshold (clean value 1% by construction) and its change, benign reports that already have the field get the item appended after theirs (at most 9 items).
- **Order tests 1 and 2** of `results/order_tests/order_tests.py` (vendored in `baseline/abl_order/`), adapted to the representation (the store of the representation), for the chosen cells, 10 seeds, with the verdict rules of `NOTES_ORDER.md`.
- **Contrasts** (cluster bootstrap over the hash_apis groups, cells = group x class, 1,000 resamples, numpy seed 0, thresholds recomputed on every resample, mean over seeds; seeds paired by index): **T1 - M3, T2 - M3, T2 - T1** on every cell (clean metrics; detection and padded-benign FPR on every attack set). "Resolved" only if the cluster interval excludes 0. No correction for the number of contrasts.
- **Checks:** the unedited scores of every model and seed reproduce its stored April logits (tolerance 2e-3); no seed of a final cell with April AUC < 0.6 (STOP for that cell, descriptive row only).

## 7. Claim rule (fixed now)

- "**T helps on clean data**" only if T - M3 clean pAUC@1e-2 is resolved positive.
- "**T helps robustness**" only if the detection under `lgbm_50_prepend` OR `random_100_prepend` is resolved higher (T - M3) AND the padded-benign FPR under the same set is NOT resolved higher by more than 1 point (a resolved FPR difference whose mean exceeds +1 point blocks the claim).
- Otherwise: "no difference shown" if the whole cluster interval lies within +-5 points, "inconclusive" if it does not; "worse" if resolved negative. Unseen-behaviour, per-family and order-test results are described, not used for these two claims.
- **Shortcut statement (T2):** I write that T2 "leans on the fields" only if, after removing the block from malware (field attack a), detection falls by more than 10 points at the clean threshold, OR (field attack b) the benign false-alarm rate with an added item rises by more than 5 points; I write that it does not if both stay below 5 points / 1 point; otherwise inconclusive. This is descriptive.

## 8. Checks, stopping rules, budget

- Checks: R0 reproduction (500 reports, token for token); T1 / T2 API-name sequences equal R0; T1 attached events = Job C matched events (500 reports); determinism of the R0 fold-9 re-run against the stored runs; the first window of every validation report equals the standard 512-token row of the representation; padding pool disjoint from validation; split hash; unedited scores = stored logits; collapsed-seed guard.
- GPU budget (T4): selection about 2.5 h (24 + 3 runs per fold at about 4 GPU-min), final training 2 x 0.5 h, attack scoring 2 x 0.4 h, white-box 3 x 1.1 h (M3, T1, T2); **estimate about 8 GPU-h; stop if the job passes 12 GPU-h**. A kernel QUEUED > 60 min follows the queue rule.

## 9. Known limits, written before the results

- Matching events to calls by order is a hypothesis supported for files and processes and weakly for registry keys (Job C); a mismatch attaches an event to a wrong call. Network traffic is mostly not matched and stays in the front block.
- The T2 fields describe what the program wrote or started; they can be a property of a malware family (shortcut risk); the field attacks measure it only for the two operations above.
- One tokenizer (trained on R0 text; the new keys `evt`, `cmd`, `file_data`, `dropped_files` are not in its training text and are spelled with sub-word pieces), one month of April, one cap of 8 items, 3 seeds in the selection.
- T cells take tokens of the 512-token window (events attached to calls make each call longer), so fewer calls fit; the model sees fewer calls than M3.

## Deviations
1. The Kaggle dataset slugs are `tm-repr-t1` and `tm-repr-t2` (not `tm-t1`, `tm-t2` as planned): Kaggle needs at least 6 characters. No effect on any number.
2. Nothing else. The selection grid, folds, seeds, reference and eligibility rule were run as written in section 4. The result of the rule (no eligible cell) was not softened: the guard was not changed after seeing the tables, and the final step was not run (section 4: "If none is eligible for a representation, report it and do not run its final step"). Sections 5 to 7 (final training, April evaluation, field attacks, order tests, contrasts) are therefore **not carried out**, and no April number exists for any choice.
