# STATUS: timeline and graph feasibility (Job C)

CPU only, in this container; no Kaggle kernel, no GPU. The public dataset `dmitrijstrizna/quo-vadis-malware-emulation` was downloaded read-only (default account `manishsinghxdev`; token never printed or committed); only `windows_emulation_trainset` (January) was extracted.

| time | event |
|---|---|
| 2026-11-30 | branch `cpu-timeline-graph` from `nebula-baseline`; dataset downloaded (0.3 GB) and the January folder extracted (4.5 GB); NOTES.md and `baseline/tg_families.py` committed BEFORE any statistic |
| 2026-11-30 | code committed in this step: `baseline/tg_measure.py`. Q0 passed (0 of 200 re-filtered reports differ from the call store; call counts also equal `reports.csv`). Timing of the first 1,000 files: 13 ms per report with 4 processes, projection 1.1 CPU-h: the FULL January set (75,298 reports) is run, as pre-registered. |
| 2026-11-30 | full pass `baseline/tg_measure.py` over all 75,298 January reports (1.0 min wall time; call counts equal `reports.csv` in every report; 0 paths with `testset`); report `baseline/tg_report.py` run (tables, constant filter, padding check on 2,000 + 2,000 reports, Q5). Deviations 1 to 4 written in NOTES.md before the parts they concern were read (1: windows_syswow64 is benign; 3: natural-order padding repeated locally; 4: post-hoc control, sensitivity, producers, injection scan). `baseline/tg_chain_scan.py` run. README written. Verdicts: timeline GO, graph NO-GO (part i fails), 7 dropped fields pass the rule. No STOP. No kernel, no GPU; nothing left running. |
