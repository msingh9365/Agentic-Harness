"""JOB E: figure of detection against the number N of appended benign calls (results.json of baseline/dil_eval.py).   (OURS)

    python -m baseline.dil_fig --results results/dilution/results.json --out results/dilution/fig_detection_vs_N.png
Palette: categorical slots 1-4 of the reference palette (validated, light mode); the contrast warning is relieved by direct labels, a legend and a different marker per model.
"""
import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NS = [0, 200, 500, 1000, 2000, 4000]
COL = {"r1d": "#257de0", "r1": "#f47230", "m3": "#00b894", "m4": "#f2a600"}
MK = {"r1d": "o", "r1": "s", "m3": "^", "m4": "D"}
LAB = {"r1d": "R1-d", "r1": "R1-b", "m3": "M3", "m4": "M4"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R = json.load(open(a.results))
    names, cells = R["names"], R["cells"]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True, dpi=200)
    for ax, src, title in zip(axes, ("rnd", "nat"), ("Random benign calls", "Natural-order benign runs")):
        ends = {}
        for f in ("r1d", "r1", "m3", "m4"):
            if f not in cells:
                continue
            idx = [0] + [names.index(f"app_{src}_{n}") for n in NS[1:]]
            m = [cells[f]["detection_mean"][j] for j in idx]
            sd = [cells[f]["detection_sd"][j] for j in idx]
            x = list(range(len(NS)))
            ax.errorbar(x, m, yerr=sd, color=COL[f], marker=MK[f], ms=6, lw=2, elinewidth=1, capsize=2, mec="white", mew=1.2, label=LAB[f], zorder=3)
            ends[f] = m[-1]
        ys, gap = {}, 6.0                                            # end labels: spread vertically so that overlapping lines keep readable names
        order = sorted(ends, key=lambda k: ends[k])
        for k_, f in enumerate(order):
            ys[f] = ends[f] if k_ == 0 else max(ends[f], ys[order[k_ - 1]] + gap)
        for f in order:
            ax.annotate(LAB[f], (len(NS) - 1, ends[f]), xytext=(len(NS) - 1 + 0.18, ys[f]), textcoords="data", va="center", fontsize=9, color="#191919", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6, shrinkA=0, shrinkB=3))
        ax.set_xticks(range(len(NS)))
        ax.set_xticklabels(["0\n(unedited)"] + [f"{n:,}" for n in NS[1:]])
        ax.set_xlim(-0.3, len(NS) - 0.1 + 0.55)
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
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    fig.suptitle("Detection of April malware when harmless calls are appended after the last call", fontsize=12, x=0.01, ha="left", color="#191919")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(a.out, facecolor="white")


if __name__ == "__main__":
    main()
