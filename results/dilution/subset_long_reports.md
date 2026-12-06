# POST-HOC (descriptive; not part of the pre-registered verdict): reports with more than 512 tokens in front of the edit point

6540 of 9399 April malware reports (69.6%) have more than 512 tokens before the append point, so their first window (M3's input) is not changed by an edit after the last call. Thresholds = the unchanged clean 1% thresholds from the full April benign set. Detection on these reports only (mean ± SD over 10 seeds). Added after the main results were read; see NOTES.md, Deviations.

| set | R1-d | R1-b | M3 | M4 | R1-d minus R1-b [95% cluster interval] | R1-d minus M3 [95% cluster interval] |
|---|---|---|---|---|---|---|
| unedited | 81.7 ± 1.5 | 79.3 ± 1.5 | 79.9 ± 2.7 | 78.9 ± 3.2 | +2.4 [-1.5, +8.2] | +1.7 [-6.1, +10.9] |
| app_rnd_200 | 73.3 ± 4.1 | 71.2 ± 3.6 | 79.9 ± 2.7 | 8.5 ± 9.5 | +2.1 [+0.2, +5.6] | -6.6 [-14.5, -0.1] |
| app_rnd_500 | 72.4 ± 4.6 | 71.3 ± 3.6 | 79.9 ± 2.7 | 5.2 ± 7.0 | +1.1 [-1.0, +4.4] | -7.6 [-15.7, -1.4] |
| app_rnd_1000 | 71.4 ± 4.4 | 71.3 ± 3.7 | 79.9 ± 2.7 | 5.2 ± 7.0 | +0.1 [-2.3, +3.3] | -8.5 [-16.6, -2.9] |
| app_rnd_2000 | 69.7 ± 5.0 | 71.3 ± 3.7 | 79.9 ± 2.7 | 5.2 ± 7.0 | -1.6 [-4.4, +1.8] | -10.3 [-18.0, -4.4] |
| app_rnd_4000 | 68.2 ± 5.1 | 71.5 ± 3.8 | 79.9 ± 2.7 | 5.2 ± 7.0 | -3.3 [-6.8, +0.1] | -11.8 [-20.1, -6.0] |
| app_nat_200 | 73.9 ± 4.0 | 71.9 ± 3.4 | 79.9 ± 2.7 | 19.0 ± 9.9 | +2.0 [+0.2, +5.3] | -6.0 [-13.9, +0.7] |
| app_nat_500 | 72.9 ± 4.4 | 72.1 ± 3.5 | 79.9 ± 2.7 | 10.7 ± 7.8 | +0.7 [-1.3, +4.0] | -7.1 [-14.9, -0.7] |
| app_nat_1000 | 72.1 ± 4.3 | 72.3 ± 3.4 | 79.9 ± 2.7 | 10.4 ± 7.8 | -0.2 [-2.9, +2.7] | -7.9 [-15.8, -2.0] |
| app_nat_2000 | 70.7 ± 4.8 | 72.8 ± 3.7 | 79.9 ± 2.7 | 10.5 ± 7.8 | -2.1 [-5.4, +1.1] | -9.3 [-16.9, -3.7] |
| app_nat_4000 | 68.9 ± 4.9 | 73.5 ± 3.9 | 79.9 ± 2.7 | 10.4 ± 7.8 | -4.6 [-8.4, -1.0] | -11.0 [-18.9, -5.1] |
| int_rnd | 73.0 ± 4.7 | 71.5 ± 3.9 | 79.9 ± 2.7 | 8.3 ± 6.1 | +1.5 [-0.7, +4.7] | -6.9 [-15.0, +1.1] |
| int_nat | 72.8 ± 4.4 | 71.4 ± 3.1 | 79.9 ± 2.7 | 14.9 ± 6.6 | +1.4 [-0.5, +4.0] | -7.2 [-14.9, -0.4] |
