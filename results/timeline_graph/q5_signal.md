# Q5: is there signal? (descriptive, January fold 9)

Logistic regression (C = 1, L2, features standardised with the training mean and SD, `max_iter` 2,000, no other tuning) on per-report graph statistics only: share of linked calls, number of components, number of non-trivial components, largest component, longest chain, edges per call, and the counts of the 50 most frequent linked API-name pairs (chosen on the training part). Trained on the fold-9 training part (66,580 reports), evaluated on the validation part (8,718). Not a model for the thesis.

| graph | validation AUC | validation pAUC@1e-2 (normalised) | reports with any linked call |
|---|---|---|---|
| with | 0.8050 | 0.1745 | 64.4% |
| without | 0.8268 | 0.1456 | 83.9% |

For scale: the same classifier on the number of calls only has validation AUC 0.4790, pAUC@1e-2 0.0104. Chance AUC is 0.5, chance pAUC@1e-2 is 0.005; the Transformer models reach validation pAUC@1e-2 of about 0.45 to 0.6 on this fold (`results/groupsplit/`).

