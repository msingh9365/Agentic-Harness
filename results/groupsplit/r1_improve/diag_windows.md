### Step 0: benign validation reports above the validation 1% threshold, by number of 512-token windows (January fold 9, no April)

Benign validation reports: 3161; mean over seeds [0, 1, 2, 3, 4] (share of the bin above that model's own validation 1% threshold). Descriptive; the grid was fixed before this table.

| windows | benign reports | R1 (variant b, epoch 2) | M3 (fold-9 training part, epoch 3) | R1 - M3 (points) | seeds where R1 > M3 |
|---|---|---|---|---|---|
| 1 | 1183 | 1.35% ± 0.29 | 1.44% ± 0.49 | -0.08 | 1 / 5 |
| 2 | 165 | 1.09% ± 0.51 | 0.73% ± 0.51 | +0.36 | 3 / 5 |
| 3-4 | 1299 | 0.37% ± 0.14 | 0.23% ± 0.16 | +0.14 | 4 / 5 |
| 5-8 | 509 | 1.49% ± 0.33 | 1.85% ± 0.78 | -0.35 | 1 / 5 |
| 9-16 | 4 | 15.00% ± 22.36 | 0.00% ± 0.00 | +15.00 | 2 / 5 |
| >16 | 1 | 20.00% ± 44.72 | 0.00% ± 0.00 | +20.00 | 1 / 5 |
| all | 3161 | 0.98% ± 0.00 | 0.97% ± 0.03 | +0.01 | 1 / 5 |

Share of ALL benign false alarms (flagged benign reports) that fall in reports with more than 8 windows, and the share of benign reports that have more than 8 windows:

- R1 (variant b, epoch 2): 2.6% of the false alarms are in reports with > 8 windows; those reports are 0.2% of the benign validation reports.
- M3 (fold-9 training part, epoch 3): 0.0% of the false alarms are in reports with > 8 windows; those reports are 0.2% of the benign validation reports.

Context (validation pAUC@1e-2, normalised, mean over seeds): 
- R1 (variant b, epoch 2): 0.586 (SD 0.061)
- M3 (fold-9 training part, epoch 3): 0.466 (SD 0.018)

Window-count distribution of the benign validation reports and of the malware validation reports (share of reports): 
- benign: 1: 37.4%, 2: 5.2%, 3-4: 41.1%, 5-8: 16.1%, 9-16: 0.1%, >16: 0.0%
- malware: 1: 32.7%, 2: 24.5%, 3-4: 25.1%, 5-8: 17.3%, 9-16: 0.3%, >16: 0.0%

### Reading (written by hand after the table; the generator is `baseline/r1i_diag.py`)

- **No sign that long benign reports drive R1's false alarms on January fold 9.** At each model's own 1% threshold both models flag the same share of benign reports overall (0.98% vs 0.97%, by construction). In the bins that hold almost all benign reports (1, 2, 3-4, 5-8 windows) the two models differ by at most 0.4 points, in both directions, with 1 to 4 of 5 seeds going each way. The two bins where R1 looks worse (9-16 and > 16 windows) hold 4 and 1 benign reports, so they say nothing.
- **The question cannot really be answered on this validation slice.** Only 5 of 3,161 benign validation reports (0.2%) have more than 8 windows. The "false-alarm share for reports with > 8 windows" that the grid logs will therefore be based on 5 reports and is reported only for completeness; it must not be used for any choice.
- **January fold 9 does not show the clean gap that the April data shows.** On this fold R1-b has a higher validation pAUC@1e-2 than the epoch-study M3 (0.586 vs 0.466 on the same 8,718 validation reports; M3 here is not exactly the final M3: its padding pool excludes 2,219 held-out benign reports). On April the sign is the opposite (R1 66.0 vs M3 70.5). A selection on January can therefore improve January pAUC without touching the April gap. This is a limit of the whole job and is repeated in the README.
- M3 here = `nebula-es-a` output `es_m3_f9` (fold-9 training part, 5 seeds, epoch 3, validation logits stored); R1 = `nebula-r1-sel-b` output (variant b, epoch 2, 5 seeds). Both read from stored kernel outputs; nothing was retrained for this step.
