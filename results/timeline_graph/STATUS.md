# STATUS: timeline and graph feasibility (Job C)

CPU only, in this container; no Kaggle kernel, no GPU. The public dataset `dmitrijstrizna/quo-vadis-malware-emulation` was downloaded read-only (default account `manishsinghxdev`; token never printed or committed); only `windows_emulation_trainset` (January) was extracted.

| time | event |
|---|---|
| 2026-11-30 | branch `cpu-timeline-graph` from `nebula-baseline`; dataset downloaded (0.3 GB) and the January folder extracted (4.5 GB); NOTES.md and `baseline/tg_families.py` committed BEFORE any statistic |
| 2026-11-30 | code committed in this step: `baseline/tg_measure.py`. Q0 passed (0 of 200 re-filtered reports differ from the call store; call counts also equal `reports.csv`). Timing of the first 1,000 files: 13 ms per report with 4 processes, projection 1.1 CPU-h: the FULL January set (75,298 reports) is run, as pre-registered. |
