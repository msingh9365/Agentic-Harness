# Part 2: a small labelling budget (April opening 36; TEST half only; 5 seeds; mean ± SD)

Fine-tuning of the final M1 / M3 (1/10 of the original lr, 1 epoch) on a random 20% of January + k labelled ADAPT reports (repeated about 1,500 / k times). Control = the same without ADAPT reports. Base = the final model without fine-tuning.
Detection = TPR at the 1% FPR threshold set on the TEST benign scores. Points x100 in the contrast tables.

## all TEST: 8442 reports (5070 malicious, 1245 groups)

| model | strategy | k | pAUC@1e-2 | detection | TPR@1e-3 | AUC |
|---|---|---|---|---|---|---|
| M1 | base (no fine-tuning) | - | 0.633 ± 0.043 | 0.736 ± 0.060 | 0.443 ± 0.078 | 0.9623 ± 0.0033 |
| M1 | control (k = 0) | - | 0.673 ± 0.024 | 0.763 ± 0.045 | 0.551 ± 0.043 | 0.9621 ± 0.0036 |
| M1 | random | 50 | 0.702 ± 0.022 | 0.785 ± 0.038 | 0.569 ± 0.083 | 0.9684 ± 0.0042 |
| M1 | uncertain | 50 | 0.671 ± 0.024 | 0.781 ± 0.031 | 0.506 ± 0.120 | 0.9643 ± 0.0046 |
| M1 | uncertain + diverse | 50 | 0.689 ± 0.030 | 0.772 ± 0.032 | 0.574 ± 0.073 | 0.9630 ± 0.0040 |
| M1 | random | 200 | 0.697 ± 0.019 | 0.785 ± 0.032 | 0.596 ± 0.064 | 0.9701 ± 0.0046 |
| M1 | uncertain | 200 | 0.692 ± 0.020 | 0.782 ± 0.032 | 0.567 ± 0.071 | 0.9642 ± 0.0030 |
| M1 | uncertain + diverse | 200 | 0.695 ± 0.016 | 0.774 ± 0.040 | 0.589 ± 0.069 | 0.9691 ± 0.0025 |
| M1 | random | 500 | 0.694 ± 0.019 | 0.784 ± 0.039 | 0.603 ± 0.058 | 0.9697 ± 0.0028 |
| M1 | uncertain | 500 | 0.694 ± 0.024 | 0.775 ± 0.041 | 0.605 ± 0.073 | 0.9655 ± 0.0026 |
| M1 | uncertain + diverse | 500 | 0.688 ± 0.027 | 0.786 ± 0.040 | 0.583 ± 0.079 | 0.9681 ± 0.0025 |
| M3 | base (no fine-tuning) | - | 0.650 ± 0.030 | 0.729 ± 0.007 | 0.514 ± 0.047 | 0.9627 ± 0.0055 |
| M3 | control (k = 0) | - | 0.663 ± 0.025 | 0.728 ± 0.008 | 0.528 ± 0.050 | 0.9627 ± 0.0058 |
| M3 | random | 50 | 0.669 ± 0.022 | 0.733 ± 0.005 | 0.566 ± 0.056 | 0.9682 ± 0.0039 |
| M3 | uncertain | 50 | 0.662 ± 0.025 | 0.731 ± 0.008 | 0.555 ± 0.069 | 0.9656 ± 0.0033 |
| M3 | uncertain + diverse | 50 | 0.663 ± 0.028 | 0.731 ± 0.011 | 0.537 ± 0.052 | 0.9661 ± 0.0042 |
| M3 | random | 200 | 0.670 ± 0.027 | 0.731 ± 0.006 | 0.560 ± 0.075 | 0.9674 ± 0.0053 |
| M3 | uncertain | 200 | 0.665 ± 0.032 | 0.733 ± 0.010 | 0.554 ± 0.077 | 0.9664 ± 0.0045 |
| M3 | uncertain + diverse | 200 | 0.669 ± 0.023 | 0.733 ± 0.006 | 0.539 ± 0.064 | 0.9678 ± 0.0047 |
| M3 | random | 500 | 0.668 ± 0.025 | 0.733 ± 0.006 | 0.548 ± 0.059 | 0.9667 ± 0.0049 |
| M3 | uncertain | 500 | 0.668 ± 0.027 | 0.734 ± 0.009 | 0.553 ± 0.070 | 0.9685 ± 0.0042 |
| M3 | uncertain + diverse | 500 | 0.669 ± 0.025 | 0.733 ± 0.007 | 0.552 ± 0.065 | 0.9665 ± 0.0045 |


### Paired contrasts on all TEST (points; cluster 95% interval; resolved = the pAUC@1e-2 interval excludes 0)

| A | minus B | pAUC@1e-2 difference [95% CI] | seeds | outcome | detection difference [CI] |
|---|---|---|---|---|---|
| M1 random k=50 | M1 control | +2.85 [+0.57, +5.07] | 5 up / 0 down | **RESOLVED higher** | +2.22 [-0.35, +5.51] |
| M1 uncertain k=50 | M1 control | -0.16 [-2.26, +1.52] | 2 up / 3 down | not resolved | +1.85 [-2.81, +4.20] |
| M1 uncertain + diverse k=50 | M1 control | +1.63 [-0.52, +3.22] | 4 up / 1 down | not resolved | +0.89 [-4.30, +2.32] |
| M1 random k=200 | M1 control | +2.45 [+0.84, +3.82] | 5 up / 0 down | **RESOLVED higher** | +2.27 [-0.41, +4.27] |
| M1 uncertain k=200 | M1 control | +1.89 [+0.12, +3.15] | 4 up / 1 down | **RESOLVED higher** | +1.95 [-2.33, +4.30] |
| M1 uncertain + diverse k=200 | M1 control | +2.16 [+0.40, +3.71] | 4 up / 1 down | **RESOLVED higher** | +1.08 [-0.70, +4.00] |
| M1 random k=500 | M1 control | +2.12 [+0.30, +3.92] | 5 up / 0 down | **RESOLVED higher** | +2.17 [-0.07, +4.50] |
| M1 uncertain k=500 | M1 control | +2.11 [+0.05, +4.30] | 4 up / 1 down | **RESOLVED higher** | +1.19 [-1.14, +4.11] |
| M1 uncertain + diverse k=500 | M1 control | +1.47 [-0.15, +3.39] | 4 up / 1 down | not resolved | +2.34 [-1.16, +4.18] |
| M1 uncertain k=50 | M1 random k=50 | -3.01 [-5.67, -0.91] | 1 up / 4 down | **RESOLVED lower** | -0.37 [-4.34, +0.32] |
| M1 uncertain + diverse k=50 | M1 random k=50 | -1.22 [-3.78, +0.54] | 2 up / 3 down | not resolved | -1.33 [-7.19, +0.40] |
| M1 uncertain k=200 | M1 random k=200 | -0.56 [-1.81, +0.52] | 1 up / 4 down | not resolved | -0.32 [-3.25, +1.96] |
| M1 uncertain + diverse k=200 | M1 random k=200 | -0.29 [-1.33, +0.91] | 2 up / 3 down | not resolved | -1.19 [-2.58, +1.56] |
| M1 uncertain k=500 | M1 random k=500 | -0.01 [-0.70, +0.74] | 3 up / 2 down | not resolved | -0.98 [-2.69, +0.84] |
| M1 uncertain + diverse k=500 | M1 random k=500 | -0.65 [-1.98, +0.95] | 2 up / 3 down | not resolved | +0.17 [-2.87, +1.39] |
| M1 control | M1 base | +4.00 [+1.18, +6.63] | 5 up / 0 down | **RESOLVED higher** | +2.69 [+0.20, +5.88] |
| M3 random k=50 | M3 control | +0.59 [-0.16, +1.51] | 3 up / 2 down | not resolved | +0.50 [-0.48, +1.27] |
| M3 uncertain k=50 | M3 control | -0.10 [-1.38, +0.80] | 3 up / 2 down | not resolved | +0.30 [-0.77, +1.11] |
| M3 uncertain + diverse k=50 | M3 control | -0.03 [-1.20, +0.97] | 3 up / 2 down | not resolved | +0.33 [-0.47, +1.28] |
| M3 random k=200 | M3 control | +0.66 [+0.13, +1.52] | 4 up / 1 down | **RESOLVED higher** | +0.29 [-0.40, +0.91] |
| M3 uncertain k=200 | M3 control | +0.22 [-0.88, +1.26] | 3 up / 2 down | not resolved | +0.46 [-0.59, +1.22] |
| M3 uncertain + diverse k=200 | M3 control | +0.57 [-0.07, +1.39] | 4 up / 1 down | not resolved | +0.49 [-0.15, +1.37] |
| M3 random k=500 | M3 control | +0.51 [+0.04, +1.14] | 4 up / 1 down | **RESOLVED higher** | +0.45 [-0.20, +0.95] |
| M3 uncertain k=500 | M3 control | +0.45 [-0.46, +1.36] | 4 up / 1 down | not resolved | +0.62 [-0.47, +1.34] |
| M3 uncertain + diverse k=500 | M3 control | +0.55 [+0.04, +1.21] | 5 up / 0 down | **RESOLVED higher** | +0.49 [-0.14, +1.29] |
| M3 uncertain k=50 | M3 random k=50 | -0.69 [-2.31, +0.39] | 0 up / 5 down | not resolved | -0.20 [-0.97, +0.63] |
| M3 uncertain + diverse k=50 | M3 random k=50 | -0.63 [-2.32, +0.65] | 2 up / 3 down | not resolved | -0.17 [-0.97, +0.94] |
| M3 uncertain k=200 | M3 random k=200 | -0.44 [-1.68, +0.43] | 2 up / 3 down | not resolved | +0.17 [-0.62, +0.87] |
| M3 uncertain + diverse k=200 | M3 random k=200 | -0.09 [-0.72, +0.50] | 2 up / 3 down | not resolved | +0.20 [-0.19, +1.03] |
| M3 uncertain k=500 | M3 random k=500 | -0.06 [-0.95, +0.75] | 2 up / 3 down | not resolved | +0.17 [-0.58, +1.02] |
| M3 uncertain + diverse k=500 | M3 random k=500 | +0.04 [-0.47, +0.60] | 2 up / 3 down | not resolved | +0.04 [-0.44, +1.08] |
| M3 control | M3 base | +1.30 [-0.33, +2.92] | 5 up / 0 down | not resolved | -0.07 [-1.08, +1.49] |
| M3 base | M1 base | +1.73 [-6.82, +8.39] | 3 up / 2 down | not resolved | -0.69 [-12.56, +5.04] |
| M3 control | M1 control | -0.97 [-8.63, +3.71] | 3 up / 2 down | not resolved | -3.46 [-15.24, +2.50] |
| M3 random k=50 | M1 random k=50 | -3.23 [-11.24, +2.17] | 1 up / 4 down | not resolved | -5.18 [-18.04, +0.82] |
| M3 uncertain k=50 | M1 uncertain k=50 | -0.92 [-8.00, +4.08] | 2 up / 3 down | not resolved | -5.01 [-15.19, +1.73] |
| M3 uncertain + diverse k=50 | M1 uncertain + diverse k=50 | -2.64 [-8.84, +2.24] | 1 up / 4 down | not resolved | -4.02 [-11.87, +1.42] |
| M3 random k=200 | M1 random k=200 | -2.76 [-9.98, +2.02] | 1 up / 4 down | not resolved | -5.44 [-16.27, +0.90] |
| M3 uncertain k=200 | M1 uncertain k=200 | -2.64 [-9.71, +2.28] | 1 up / 4 down | not resolved | -4.94 [-15.11, +1.39] |
| M3 uncertain + diverse k=200 | M1 uncertain + diverse k=200 | -2.56 [-9.88, +2.12] | 1 up / 4 down | not resolved | -4.05 [-16.88, +1.54] |
| M3 random k=500 | M1 random k=500 | -2.58 [-10.07, +2.55] | 1 up / 4 down | not resolved | -5.18 [-17.69, +1.11] |
| M3 uncertain k=500 | M1 uncertain k=500 | -2.63 [-10.05, +2.23] | 1 up / 4 down | not resolved | -4.03 [-17.50, +1.39] |
| M3 uncertain + diverse k=500 | M1 uncertain + diverse k=500 | -1.89 [-9.74, +2.57] | 1 up / 4 down | not resolved | -5.31 [-16.85, +1.73] |


## TEST-unseen: 5607 reports (3811 malicious, 947 groups)

| model | strategy | k | pAUC@1e-2 | detection | TPR@1e-3 | AUC |
|---|---|---|---|---|---|---|
| M1 | base (no fine-tuning) | - | 0.623 ± 0.055 | 0.692 ± 0.075 | 0.399 ± 0.126 | 0.9501 ± 0.0055 |
| M1 | control (k = 0) | - | 0.657 ± 0.032 | 0.730 ± 0.053 | 0.445 ± 0.105 | 0.9491 ± 0.0047 |
| M1 | random | 50 | 0.678 ± 0.031 | 0.754 ± 0.037 | 0.450 ± 0.103 | 0.9580 ± 0.0042 |
| M1 | uncertain | 50 | 0.655 ± 0.028 | 0.747 ± 0.048 | 0.470 ± 0.113 | 0.9519 ± 0.0065 |
| M1 | uncertain + diverse | 50 | 0.669 ± 0.040 | 0.720 ± 0.048 | 0.489 ± 0.116 | 0.9509 ± 0.0043 |
| M1 | random | 200 | 0.675 ± 0.029 | 0.755 ± 0.041 | 0.476 ± 0.109 | 0.9598 ± 0.0068 |
| M1 | uncertain | 200 | 0.675 ± 0.031 | 0.750 ± 0.043 | 0.492 ± 0.120 | 0.9516 ± 0.0056 |
| M1 | uncertain + diverse | 200 | 0.669 ± 0.032 | 0.733 ± 0.055 | 0.452 ± 0.099 | 0.9591 ± 0.0043 |
| M1 | random | 500 | 0.667 ± 0.031 | 0.737 ± 0.047 | 0.447 ± 0.138 | 0.9588 ± 0.0039 |
| M1 | uncertain | 500 | 0.670 ± 0.032 | 0.738 ± 0.050 | 0.449 ± 0.137 | 0.9525 ± 0.0039 |
| M1 | uncertain + diverse | 500 | 0.660 ± 0.041 | 0.732 ± 0.058 | 0.455 ± 0.093 | 0.9580 ± 0.0040 |
| M3 | base (no fine-tuning) | - | 0.615 ± 0.020 | 0.677 ± 0.008 | 0.482 ± 0.039 | 0.9491 ± 0.0072 |
| M3 | control (k = 0) | - | 0.627 ± 0.018 | 0.680 ± 0.006 | 0.499 ± 0.055 | 0.9493 ± 0.0077 |
| M3 | random | 50 | 0.628 ± 0.023 | 0.678 ± 0.005 | 0.525 ± 0.053 | 0.9563 ± 0.0052 |
| M3 | uncertain | 50 | 0.629 ± 0.020 | 0.678 ± 0.005 | 0.511 ± 0.066 | 0.9524 ± 0.0055 |
| M3 | uncertain + diverse | 50 | 0.635 ± 0.016 | 0.682 ± 0.008 | 0.521 ± 0.070 | 0.9531 ± 0.0061 |
| M3 | random | 200 | 0.634 ± 0.024 | 0.679 ± 0.004 | 0.547 ± 0.079 | 0.9555 ± 0.0063 |
| M3 | uncertain | 200 | 0.635 ± 0.026 | 0.681 ± 0.006 | 0.543 ± 0.093 | 0.9529 ± 0.0061 |
| M3 | uncertain + diverse | 200 | 0.637 ± 0.019 | 0.680 ± 0.007 | 0.543 ± 0.061 | 0.9550 ± 0.0062 |
| M3 | random | 500 | 0.631 ± 0.024 | 0.679 ± 0.005 | 0.544 ± 0.075 | 0.9542 ± 0.0061 |
| M3 | uncertain | 500 | 0.633 ± 0.025 | 0.681 ± 0.008 | 0.531 ± 0.077 | 0.9558 ± 0.0056 |
| M3 | uncertain + diverse | 500 | 0.634 ± 0.020 | 0.681 ± 0.006 | 0.546 ± 0.077 | 0.9539 ± 0.0054 |


### Paired contrasts on TEST-unseen (points; cluster 95% interval; resolved = the pAUC@1e-2 interval excludes 0)

| A | minus B | pAUC@1e-2 difference [95% CI] | seeds | outcome | detection difference [CI] |
|---|---|---|---|---|---|
| M1 random k=50 | M1 control | +2.02 [-0.57, +4.22] | 4 up / 1 down | not resolved | +2.39 [-0.70, +5.63] |
| M1 uncertain k=50 | M1 control | -0.25 [-3.98, +1.87] | 2 up / 3 down | not resolved | +1.66 [-4.86, +4.06] |
| M1 uncertain + diverse k=50 | M1 control | +1.18 [-1.62, +3.49] | 4 up / 1 down | not resolved | -1.05 [-5.14, +1.11] |
| M1 random k=200 | M1 control | +1.77 [-0.45, +3.22] | 5 up / 0 down | not resolved | +2.45 [-0.42, +4.47] |
| M1 uncertain k=200 | M1 control | +1.79 [-0.29, +3.20] | 4 up / 1 down | not resolved | +1.96 [-2.51, +4.34] |
| M1 uncertain + diverse k=200 | M1 control | +1.21 [-0.96, +3.31] | 5 up / 0 down | not resolved | +0.27 [-1.24, +4.16] |
| M1 random k=500 | M1 control | +0.97 [-1.69, +3.11] | 3 up / 2 down | not resolved | +0.71 [-0.79, +3.91] |
| M1 uncertain k=500 | M1 control | +1.29 [-1.32, +3.38] | 3 up / 2 down | not resolved | +0.80 [-1.53, +3.84] |
| M1 uncertain + diverse k=500 | M1 control | +0.25 [-1.83, +3.50] | 2 up / 3 down | not resolved | +0.20 [-3.11, +4.57] |
| M1 uncertain k=50 | M1 random k=50 | -2.27 [-6.04, +0.39] | 1 up / 4 down | not resolved | -0.73 [-6.01, +0.47] |
| M1 uncertain + diverse k=50 | M1 random k=50 | -0.84 [-4.58, +1.91] | 3 up / 2 down | not resolved | -3.45 [-9.56, +0.42] |
| M1 uncertain k=200 | M1 random k=200 | +0.03 [-1.39, +1.29] | 3 up / 2 down | not resolved | -0.49 [-3.82, +2.48] |
| M1 uncertain + diverse k=200 | M1 random k=200 | -0.56 [-2.08, +1.26] | 1 up / 4 down | not resolved | -2.18 [-3.95, +1.97] |
| M1 uncertain k=500 | M1 random k=500 | +0.32 [-0.53, +1.20] | 4 up / 1 down | not resolved | +0.09 [-2.05, +1.16] |
| M1 uncertain + diverse k=500 | M1 random k=500 | -0.72 [-2.45, +2.29] | 2 up / 3 down | not resolved | -0.50 [-4.15, +2.18] |
| M1 control | M1 base | +3.45 [+0.30, +6.64] | 5 up / 0 down | **RESOLVED higher** | +3.78 [-0.40, +7.55] |
| M3 random k=50 | M3 control | +0.11 [-0.69, +1.39] | 3 up / 2 down | not resolved | -0.17 [-1.28, +0.56] |
| M3 uncertain k=50 | M3 control | +0.20 [-0.59, +1.12] | 3 up / 2 down | not resolved | -0.14 [-1.08, +0.72] |
| M3 uncertain + diverse k=50 | M3 control | +0.80 [-0.04, +2.15] | 5 up / 0 down | not resolved | +0.23 [-0.53, +1.22] |
| M3 random k=200 | M3 control | +0.70 [-0.05, +2.27] | 4 up / 1 down | not resolved | -0.09 [-0.69, +0.43] |
| M3 uncertain k=200 | M3 control | +0.78 [-0.28, +2.34] | 4 up / 1 down | not resolved | +0.08 [-0.90, +0.99] |
| M3 uncertain + diverse k=200 | M3 control | +0.94 [-0.08, +2.92] | 5 up / 0 down | not resolved | +0.06 [-0.53, +0.92] |
| M3 random k=500 | M3 control | +0.40 [-0.23, +1.67] | 4 up / 1 down | not resolved | -0.06 [-0.71, +0.46] |
| M3 uncertain k=500 | M3 control | +0.52 [-0.48, +1.89] | 4 up / 1 down | not resolved | +0.12 [-0.84, +0.92] |
| M3 uncertain + diverse k=500 | M3 control | +0.68 [-0.04, +1.97] | 4 up / 1 down | not resolved | +0.08 [-0.31, +0.92] |
| M3 uncertain k=50 | M3 random k=50 | +0.09 [-1.07, +1.08] | 2 up / 3 down | not resolved | +0.03 [-0.80, +1.25] |
| M3 uncertain + diverse k=50 | M3 random k=50 | +0.69 [-0.43, +2.23] | 3 up / 2 down | not resolved | +0.40 [-0.62, +1.87] |
| M3 uncertain k=200 | M3 random k=200 | +0.08 [-0.73, +0.70] | 4 up / 1 down | not resolved | +0.17 [-0.71, +0.86] |
| M3 uncertain + diverse k=200 | M3 random k=200 | +0.24 [-0.22, +0.96] | 3 up / 2 down | not resolved | +0.16 [-0.35, +0.97] |
| M3 uncertain k=500 | M3 random k=500 | +0.12 [-0.72, +0.91] | 4 up / 1 down | not resolved | +0.17 [-0.73, +0.96] |
| M3 uncertain + diverse k=500 | M3 random k=500 | +0.28 [-0.20, +0.90] | 4 up / 1 down | not resolved | +0.14 [-0.42, +1.08] |
| M3 control | M3 base | +1.19 [-0.44, +3.22] | 5 up / 0 down | not resolved | +0.31 [-1.35, +1.19] |
| M3 base | M1 base | -0.74 [-12.32, +8.28] | 3 up / 2 down | not resolved | -1.58 [-18.35, +3.85] |
| M3 control | M1 control | -3.00 [-13.31, +5.28] | 1 up / 4 down | not resolved | -5.06 [-20.32, +0.36] |
| M3 random k=50 | M1 random k=50 | -4.91 [-16.09, +4.88] | 0 up / 5 down | not resolved | -7.63 [-24.56, -0.59] |
| M3 uncertain k=50 | M1 uncertain k=50 | -2.55 [-12.46, +5.68] | 3 up / 2 down | not resolved | -6.86 [-20.45, -0.09] |
| M3 uncertain + diverse k=50 | M1 uncertain + diverse k=50 | -3.39 [-12.25, +3.67] | 1 up / 4 down | not resolved | -3.78 [-16.15, -0.03] |
| M3 random k=200 | M1 random k=200 | -4.07 [-14.08, +4.48] | 0 up / 5 down | not resolved | -7.60 [-23.09, -0.79] |
| M3 uncertain k=200 | M1 uncertain k=200 | -4.01 [-13.19, +3.83] | 1 up / 4 down | not resolved | -6.94 [-21.42, -0.30] |
| M3 uncertain + diverse k=200 | M1 uncertain + diverse k=200 | -3.27 [-14.12, +4.65] | 1 up / 4 down | not resolved | -5.26 [-22.19, +0.07] |
| M3 random k=500 | M1 random k=500 | -3.56 [-15.16, +5.58] | 0 up / 5 down | not resolved | -5.83 [-23.55, -0.46] |
| M3 uncertain k=500 | M1 uncertain k=500 | -3.76 [-14.81, +5.63] | 1 up / 4 down | not resolved | -5.74 [-23.13, -0.46] |
| M3 uncertain + diverse k=500 | M1 uncertain + diverse k=500 | -2.57 [-14.58, +4.82] | 2 up / 3 down | not resolved | -5.18 [-23.74, +0.55] |

