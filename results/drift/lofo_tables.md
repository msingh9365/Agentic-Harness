# Part 1: leave one family out (April opening 35; 3 seeds per cell; Gap = LOFO model minus the final model on the same family, same seed index)

Family set = April malware of the family + ALL April benign reports. Detection = TPR at the 1% FPR threshold set on the April benign reports. Values in points x100 are marked; otherwise 0-1 scale. Mean ± SD over 3 seeds.

## M1 (flatten head, final v2-PE)

| family | April reports | pAUC@1e-2 seen | pAUC@1e-2 LOFO | gap pAUC (points) [cluster 95% CI] | seeds | outcome | detection seen | detection LOFO | gap detection (points) [CI] | AUC seen | AUC LOFO |
|---|---|---|---|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 0.764 ± 0.042 | 0.268 ± 0.022 | -49.6 [-64.3, -34.7] | 0 up / 3 down | **RESOLVED worse** | 0.838 | 0.363 | -47.6 [-64.8, -29.5] | 0.9754 | 0.8774 |
| coinminer | 1684 | 0.722 ± 0.076 | 0.137 ± 0.018 | -58.5 [-79.2, -26.5] | 0 up / 3 down | **RESOLVED worse** | 0.841 | 0.166 | -67.6 [-84.1, -29.5] | 0.9671 | 0.8399 |
| dropper | 252 | 0.703 ± 0.042 | 0.477 ± 0.046 | -22.5 [-33.8, -12.0] | 0 up / 3 down | **RESOLVED worse** | 0.794 | 0.583 | -21.0 [-34.5, -10.6] | 0.9478 | 0.9131 |
| keylogger | 1041 | 0.686 ± 0.089 | 0.057 ± 0.010 | -62.9 [-74.0, -30.5] | 0 up / 3 down | **RESOLVED worse** | 0.836 | 0.070 | -76.6 [-87.3, -45.2] | 0.9844 | 0.7804 |
| ransomware | 2139 | 0.564 ± 0.033 | 0.090 ± 0.033 | -47.4 [-68.4, -12.8] | 0 up / 3 down | **RESOLVED worse** | 0.669 | 0.176 | -49.3 [-71.7, -10.3] | 0.9389 | 0.8283 |
| rat | 1258 | 0.779 ± 0.041 | 0.351 ± 0.106 | -42.7 [-54.2, -15.5] | 0 up / 3 down | **RESOLVED worse** | 0.881 | 0.580 | -30.1 [-51.7, -7.5] | 0.9856 | 0.9408 |
| trojan | 1085 | 0.755 ± 0.010 | 0.236 ± 0.090 | -51.9 [-68.5, -29.9] | 0 up / 3 down | **RESOLVED worse** | 0.806 | 0.335 | -47.0 [-63.0, -23.1] | 0.9824 | 0.9027 |


## M3 (attention pooling + balanced padding)

| family | April reports | pAUC@1e-2 seen | pAUC@1e-2 LOFO | gap pAUC (points) [cluster 95% CI] | seeds | outcome | detection seen | detection LOFO | gap detection (points) [CI] | AUC seen | AUC LOFO |
|---|---|---|---|---|---|---|---|---|---|---|---|
| backdoor | 1940 | 0.727 ± 0.019 | 0.350 ± 0.035 | -37.7 [-54.2, -21.6] | 0 up / 3 down | **RESOLVED worse** | 0.804 | 0.588 | -21.6 [-41.3, -4.5] | 0.9684 | 0.9290 |
| coinminer | 1684 | 0.612 ± 0.018 | 0.106 ± 0.004 | -50.6 [-76.0, -16.2] | 0 up / 3 down | **RESOLVED worse** | 0.703 | 0.140 | -56.4 [-80.9, -18.4] | 0.9774 | 0.7651 |
| dropper | 252 | 0.734 ± 0.030 | 0.602 ± 0.009 | -13.2 [-25.8, -4.6] | 0 up / 3 down | **RESOLVED worse** | 0.825 | 0.652 | -17.3 [-31.2, -6.7] | 0.9540 | 0.9255 |
| keylogger | 1041 | 0.778 ± 0.025 | 0.071 ± 0.007 | -70.7 [-85.5, -23.8] | 0 up / 3 down | **RESOLVED worse** | 0.902 | 0.107 | -79.5 [-91.1, -33.9] | 0.9916 | 0.6859 |
| ransomware | 2139 | 0.599 ± 0.014 | 0.069 ± 0.019 | -53.0 [-72.7, -18.3] | 0 up / 3 down | **RESOLVED worse** | 0.700 | 0.126 | -57.4 [-74.9, -22.1] | 0.9373 | 0.8389 |
| rat | 1258 | 0.738 ± 0.032 | 0.530 ± 0.062 | -20.9 [-37.4, -4.3] | 0 up / 3 down | **RESOLVED worse** | 0.864 | 0.757 | -10.7 [-39.0, -2.2] | 0.9801 | 0.9610 |
| trojan | 1085 | 0.747 ± 0.016 | 0.365 ± 0.038 | -38.2 [-58.8, -15.4] | 0 up / 3 down | **RESOLVED worse** | 0.811 | 0.470 | -34.1 [-55.5, -12.1] | 0.9729 | 0.9007 |


## Main contrast: (M3 gap) minus (M1 gap) in pAUC@1e-2 (points; positive = M3 loses less on an unseen family)

| family | M1 gap | M3 gap | M3 gap - M1 gap [cluster 95% CI] | seeds | outcome | same, detection [CI] |
|---|---|---|---|---|---|---|
| backdoor | -49.6 | -37.7 | +11.9 [-1.6, +27.0] | 3 up / 0 down | not resolved | +26.0 [+6.5, +46.4] |
| coinminer | -58.5 | -50.6 | +7.9 [-7.4, +25.5] | 3 up / 0 down | not resolved | +11.2 [-13.6, +42.2] |
| dropper | -22.5 | -13.2 | +9.3 [-1.0, +19.0] | 2 up / 1 down | not resolved | +3.7 [-4.8, +12.3] |
| keylogger | -62.9 | -70.7 | -7.8 [-16.0, +12.4] | 0 up / 3 down | not resolved | -2.9 [-8.4, +17.5] |
| ransomware | -47.4 | -53.0 | -5.6 [-11.1, -1.1] | 0 up / 3 down | **RESOLVED M3 loses more** | -8.1 [-20.0, +0.2] |
| rat | -42.7 | -20.9 | +21.9 [+3.3, +32.0] | 3 up / 0 down | **RESOLVED M3 loses less** | +19.4 [-3.6, +42.2] |
| trojan | -51.9 | -38.2 | +13.7 [+1.2, +26.6] | 3 up / 0 down | **RESOLVED M3 loses less** | +12.9 [-7.4, +25.3] |
| **mean of the 7 families** | -47.9 | -40.6 | +7.3 [+2.1, +12.5] | 3 up / 0 down | **RESOLVED M3 loses less** | +8.9 [+1.4, +15.9] |


dropper has only 252 April reports, so its interval is wide. The mean row is the unweighted mean of the 7 per-family contrasts (one statistic per bootstrap draw).

## Is the model otherwise intact? Clean set = April without the malware of the held-out family (descriptive; mean over 3 seeds)

| held-out family | model | pAUC@1e-2 seen | pAUC@1e-2 LOFO | AUC seen | AUC LOFO | detection seen | detection LOFO |
|---|---|---|---|---|---|---|---|
| backdoor | M1 | 0.685 | 0.669 | 0.9661 | 0.9650 | 0.791 | 0.753 |
| backdoor | M3 | 0.676 | 0.680 | 0.9669 | 0.9664 | 0.777 | 0.772 |
| coinminer | M1 | 0.697 | 0.714 | 0.9683 | 0.9638 | 0.792 | 0.802 |
| coinminer | M3 | 0.703 | 0.715 | 0.9650 | 0.9632 | 0.800 | 0.794 |
| dropper | M1 | 0.702 | 0.641 | 0.9686 | 0.9525 | 0.801 | 0.736 |
| dropper | M3 | 0.686 | 0.718 | 0.9676 | 0.9704 | 0.781 | 0.791 |
| keylogger | M1 | 0.704 | 0.699 | 0.9660 | 0.9547 | 0.797 | 0.770 |
| keylogger | M3 | 0.675 | 0.676 | 0.9642 | 0.9633 | 0.768 | 0.770 |
| ransomware | M1 | 0.742 | 0.739 | 0.9766 | 0.9745 | 0.840 | 0.823 |
| ransomware | M3 | 0.713 | 0.740 | 0.9760 | 0.9762 | 0.807 | 0.808 |
| rat | M1 | 0.690 | 0.600 | 0.9653 | 0.9583 | 0.788 | 0.739 |
| rat | M3 | 0.679 | 0.697 | 0.9652 | 0.9675 | 0.770 | 0.785 |
| trojan | M1 | 0.695 | 0.649 | 0.9662 | 0.9558 | 0.800 | 0.756 |
| trojan | M3 | 0.679 | 0.716 | 0.9665 | 0.9672 | 0.779 | 0.789 |

