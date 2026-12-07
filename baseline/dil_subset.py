"""
JOB E, POST-HOC descriptive analysis (written after the pre-registered results were read; not used for the verdict; recorded as a deviation in NOTES.md): detection on the reports whose first 512 tokens an edit
after the last call does NOT change (the reports with more than 512 tokens in front of the append point; 63.4% of all April reports, 69.6% of the malware), so that the change of a score is not the effect of the last, partly empty window being filled. Thresholds are the
unchanged clean 1% thresholds of the full April benign set. Same bootstrap draws as dil_eval.   (OURS)

    python -m baseline.dil_subset --scores results/dilution --meta results/dilution/sets_meta.npz --out results/dilution
"""
import argparse
import json
import os

import numpy as np

from baseline.dil_eval import FAMS, DISP, load, thr_of, fmt_ci


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    from baseline.twolevel_eval import april_meta
    ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    y = np.load(os.path.join(ROOT, "results", "logits", "labels.npz"))["y_test"].astype(int)
    _, _, groups = april_meta()
    Z, extra = load(a.scores)
    names = extra["r1d"]["names"]
    meta = np.load(a.meta)
    nm_i = [str(x) for x in meta["names"]]
    L = ~meta["first512_changed"][nm_i.index("app_rnd_200")]             # reports with > 512 tokens in front of the append point (the same for every append / interleave set)
    n = len(y)
    fams = [f for f in FAMS if f in Z]

    def det(Zf, idx_b, idx_m):
        d = np.zeros(Zf.shape[1])
        for s in range(Zf.shape[0]):
            t = thr_of(Zf[s, 0], idx_b)
            d += (Zf[s][:, idx_m] > t).mean(1)
        return d / Zf.shape[0]
    full_b = np.where(y == 0)[0]
    mal_L = np.where((y == 1) & L)[0]
    point = {f: det(Z[f], full_b, mal_L) * 100 for f in fams}
    sd = {f: np.array([(Z[f][s][:, mal_L] > thr_of(Z[f][s, 0], full_b)).mean(1) for s in range(Z[f].shape[0])]).std(0, ddof=1) * 100 for f in fams}
    members = {}
    for c in (0, 1):
        idx = np.where(y == c)[0]
        u, inv = np.unique(groups[idx], return_inverse=True)
        members[c] = [idx[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(0)
    D = np.zeros((a.boot, len(fams), len(names)))
    for b in range(a.boot):
        sel = np.concatenate([np.concatenate([members[c][i] for i in rng.integers(0, len(members[c]), len(members[c]))]) for c in (0, 1)])
        idx_b, idx_m = sel[y[sel] == 0], sel[(y[sel] == 1) & L[sel]]
        for k, f in enumerate(fams):
            D[b, k] = det(Z[f], idx_b, idx_m)
    fi = {f: k for k, f in enumerate(fams)}
    pct = lambda x: np.percentile(x, [2.5, 97.5], axis=0)
    out = {"n_malware_subset": int(len(mal_L)), "share_of_malware": float(len(mal_L) / (y == 1).sum()), "point": {f: point[f].tolist() for f in fams}, "contrasts": {}}
    lines = ["# POST-HOC (descriptive; not part of the pre-registered verdict): reports with more than 512 tokens in front of the edit point", "",
             f"{len(mal_L)} of {int((y == 1).sum())} April malware reports ({100 * len(mal_L) / (y == 1).sum():.1f}%) have more than 512 tokens before the append point, so their first window (M3's input) is not changed by an edit after the last call. Thresholds = the unchanged clean 1% thresholds from the full April benign set. Detection on these reports only (mean ± SD over 10 seeds). Added after the main results were read; see NOTES.md, Deviations.", "",
             "| set | " + " | ".join(DISP[f] for f in fams) + " | R1-d minus R1-b [95% cluster interval] | R1-d minus M3 [95% cluster interval] |", "|---|" + "---|" * (len(fams) + 2)]
    for j, nm in enumerate(names):
        if nm.startswith("pa_"):
            continue                                                    # prepending changes the first window of every report
        c1 = (D[:, fi["r1d"], j] - D[:, fi["r1"], j]) * 100
        c2 = (D[:, fi["r1d"], j] - D[:, fi["m3"], j]) * 100
        p1, p2 = point["r1d"][j] - point["r1"][j], point["r1d"][j] - point["m3"][j]
        out["contrasts"][nm] = {"r1d-r1": [p1, *pct(c1)], "r1d-m3": [p2, *pct(c2)]}
        lines.append(f"| {nm} | " + " | ".join(f"{point[f][j]:.1f} ± {sd[f][j]:.1f}" for f in fams) + f" | {fmt_ci(p1, *pct(c1))} | {fmt_ci(p2, *pct(c2))} |")
    open(os.path.join(a.out, "subset_long_reports.md"), "w").write("\n".join(lines) + "\n")
    json.dump(out, open(os.path.join(a.out, "subset_long_reports.json"), "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
