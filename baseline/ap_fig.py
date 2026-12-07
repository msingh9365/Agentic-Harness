"""JOB F: figure of detection against the number N of appended benign calls, old models (dashed) and new cells (solid) (results.json of baseline/ap_eval.py).   (OURS)

    python -m baseline.ap_fig --results results/append_padding/results.json --out results/append_padding/fig_detection_vs_N.png
"""
import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NS = [0, 200, 500, 1000, 2000, 4000]
COL = {"m3": "#00b894", "m3a": "#007a62", "r1d": "#f47230", "r1da": "#257de0", "r1dao": "#7a3ec8"}
MK = {"m3": "^", "m3a": "^", "r1d": "o", "r1da": "o", "r1dao": "s"}
LAB = {"m3": "M3", "m3a": "M3-A", "r1d": "R1-d", "r1da": "R1d-A", "r1dao": "R1d-AO"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R = json.load(open(a.results))
    names, cells = R["sets"], R["cells"]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6), sharey=True, dpi=200)
    for ax, src, title in zip(axes, ("rnd", "nat"), ("Random benign calls", "Natural-order benign runs")):
        ends = {}
        for f in R["models"]:
            idx = [names.index("unedited")] + [names.index(f"app_{src}_{n}") for n in NS[1:]]
            m = [cells[f]["detection_mean"][j] for j in idx]
            sd = [cells[f]["detection_sd"][j] for j in idx]
            old = f in ("m3", "r1d")
            ax.errorbar(list(range(len(NS))), m, yerr=sd, color=COL[f], marker=MK[f], ms=6, lw=2, ls="--" if old else "-", elinewidth=1, capsize=2, mec="white", mew=1.2, label=LAB[f] + (" (old)" if old else " (new)"), zorder=3)
            ends[f] = m[-1]
        order = sorted(ends, key=lambda k: ends[k])
        ys = {}
        for k_, f in enumerate(order):
            ys[f] = ends[f] if k_ == 0 else max(ends[f], ys[order[k_ - 1]] + 6.0)
        for f in order:
            ax.annotate(LAB[f], (len(NS) - 1, ends[f]), xytext=(len(NS) - 1 + 0.18, ys[f]), textcoords="data", va="center", fontsize=9, color="#191919", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6))
        ax.set_xticks(range(len(NS)))
        ax.set_xticklabels(["0\n(unedited)"] + [f"{n:,}" for n in NS[1:]])
        ax.set_xlim(-0.3, len(NS) + 0.6)
        ax.set_title(title, fontsize=11, color="#191919", loc="left")
        ax.set_xlabel("benign calls appended after the last call (N)", fontsize=9, color="#666666")
        ax.grid(axis="y", color="#e6e6e6", lw=0.8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#bbbbbb")
        ax.tick_params(colors="#666666", labelsize=8.5)
    axes[0].set_ylabel("detection at the clean 1% threshold (%)\n(mean of 10 seeds, bars = SD)", fontsize=9, color="#666666")
    axes[0].set_ylim(0, 100)
    axes[0].legend(frameon=False, fontsize=8.5, loc="lower left")
    fig.suptitle("Detection of April malware when harmless calls are appended: models trained without (dashed) and with (solid) appended padding", fontsize=11, x=0.01, ha="left", color="#191919")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(a.out, facecolor="white")


if __name__ == "__main__":
    main()
