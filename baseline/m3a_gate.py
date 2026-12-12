"""
JOB I gate (CPU; January validation numbers only; no April file is opened). The rule is section 3 of results/m3a_seeds/NOTES.md = Job F's rule (baseline/ap_select.eligible), fixed before any training run.   (OURS)

    python -m baseline.m3a_gate --runs9 <fold-9 run dir with m3ref/ and m3A/> --runs4 <fold-4 run dir> --out results/m3a_seeds [--old9 <Job F fold-9 runs> --old4 <Job F fold-4 runs>]

M3-A (m3A) epoch 3 against M3 (m3ref) epoch 3, seeds 3-12, both folds. Writes gate_fold9.md, gate_fold4.md, gate.json and, only if passed, choice.json (final_cells m3A epoch 3).
The paired t intervals and the 13-seed pooled view (with --old9/--old4) are context only and decide nothing.
"""
import argparse
import json
import math
import os

import numpy as np

from baseline.ap_select import KEYS, eligible, rec_of

SEEDS = list(range(3, 13))
OLD_SEEDS = [0, 1, 2]
EPOCH = 3
T975 = {2: 4.303, 9: 2.262, 12: 2.179}                    # two-sided 95 % t quantiles for n - 1 degrees of freedom
SHOW = ["pauc", "R20", "R100", "A200", "A1000", "IL", "fpr_A1000"]


def load(runs, cell, seeds, epoch=EPOCH):
    """{metric: array over seeds} at `epoch`"""
    out = {k: [] for k in KEYS}
    for s in seeds:
        r = json.load(open(os.path.join(runs, cell, f"seed{s}.json")))
        assert r["split_hash_asserted"] and r["seed"] == s and r["cell"] == cell, (cell, s)
        rec = [p for p in r["per_epoch"] if p["epoch"] == epoch]
        assert len(rec) == 1, (cell, s, epoch)
        for k, v in rec_of(rec[0]).items():
            out[k].append(v)
    return {k: np.array(v, dtype=float) for k, v in out.items()}


def paired(c, ref, k):
    d = c[k] - ref[k]
    n = len(d)
    half = T975.get(n - 1, 1.96) * d.std(ddof=1) / math.sqrt(n) if n > 1 else float("nan")
    return {"mean": float(d.mean()), "lo": float(d.mean() - half), "hi": float(d.mean() + half), "above": int((d > 0).sum()), "below": int((d < 0).sum()), "n": n}


def fold_md(fold, c, ref, ok, why, pooled=None):
    L = [f"# Job I gate, January fold {fold} (validation only, seeds {SEEDS[0]}-{SEEDS[-1]}, epoch {EPOCH}; no April number)", "",
         f"**Gate on this fold: {'PASS' if ok else 'FAIL'}**" + ("" if ok else f" ({'; '.join(why)})"), "",
         "Mean over 10 seeds (SD in brackets). Detection = share of validation malware above the clean 1 % threshold of the same model and seed; FPR = share of validation benign above it after the same edit.", "",
         "| model | " + " | ".join(SHOW) + " | AUC min |", "|---|" + "---|" * (len(SHOW) + 1)]
    for name, d in (("M3 (ref)", ref), ("M3-A", c)):
        L.append(f"| {name} | " + " | ".join(f"{d[k].mean():.3f} ({d[k].std(ddof=1):.3f})" for k in SHOW) + f" | {d['auc'].min():.3f} |")
    L.append(f"| limit for M3-A | {ref['pauc'].mean() - 0.02:.3f} | {ref['R20'].mean() - 0.02:.3f} | {ref['R100'].mean() - 0.02:.3f} | | | | 0.020 | 0.600 |")
    L += ["", "## Paired difference M3-A minus M3 (same seed), points, mean [95 % t interval], seeds above / below (context only)", "", "| metric | mean | 95 % interval | above / below |", "|---|---|---|---|"]
    for k in SHOW:
        p = paired(c, ref, k)
        L.append(f"| {k} | {100 * p['mean']:+.1f} | [{100 * p['lo']:+.1f}, {100 * p['hi']:+.1f}] | {p['above']} / {p['below']} |")
    if pooled:
        pc, pr = pooled
        L += ["", "## Pooled 13 seeds (Job F seeds 0-2 + these 10; context only, decides nothing)", "", "| model | " + " | ".join(SHOW) + " |", "|---|" + "---|" * len(SHOW)]
        for name, d in (("M3 (ref)", pr), ("M3-A", pc)):
            L.append(f"| {name} | " + " | ".join(f"{d[k].mean():.3f}" for k in SHOW) + " |")
        L.append("| paired diff (pts) | " + " | ".join(f"{100 * paired(pc, pr, k)['mean']:+.1f} [{100 * paired(pc, pr, k)['lo']:+.1f}, {100 * paired(pc, pr, k)['hi']:+.1f}]" for k in SHOW) + " |")
    return "\n".join(L) + "\n"


def gate(runs, old=None):
    """runs = {fold: dir}; returns (passed, per-fold dict, markdown per fold)"""
    res, mds = {}, {}
    for f, d in runs.items():
        c, ref = load(d, "m3A", SEEDS), load(d, "m3ref", SEEDS)
        ok, why = eligible(c, ref)
        pooled = None
        if old and old.get(f):
            oc, orf = load(old[f], "m3A", OLD_SEEDS), load(old[f], "m3ref", OLD_SEEDS)
            pooled = ({k: np.concatenate([oc[k], c[k]]) for k in KEYS}, {k: np.concatenate([orf[k], ref[k]]) for k in KEYS})
        res[f] = {"pass": bool(ok), "why_not": why, "m3A": {k: float(c[k].mean()) for k in KEYS}, "m3ref": {k: float(ref[k].mean()) for k in KEYS},
                  "paired": {k: paired(c, ref, k) for k in SHOW}, "pooled13": pooled and {k: paired(pooled[0], pooled[1], k) for k in SHOW}}
        mds[f] = fold_md(f, c, ref, ok, why, pooled)
    return all(r["pass"] for r in res.values()), res, mds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs9", required=True)
    ap.add_argument("--runs4", required=True)
    ap.add_argument("--old9", default=None)
    ap.add_argument("--old4", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    passed, res, mds = gate({9: a.runs9, 4: a.runs4}, {9: a.old9, 4: a.old4})
    os.makedirs(a.out, exist_ok=True)
    for f, md in mds.items():
        open(os.path.join(a.out, f"gate_fold{f}.md"), "w").write(md)
    json.dump({"rule": "results/m3a_seeds/NOTES.md section 3 (= Job F section 4)", "cell": "m3A", "epoch": EPOCH, "seeds": SEEDS, "passed": passed, "folds": {str(f): r for f, r in res.items()}},
              open(os.path.join(a.out, "gate.json"), "w"), indent=1)
    if passed:
        json.dump({"rule": "results/m3a_seeds/NOTES.md section 3", "final_cells": [{"cell": "m3A", "epoch": EPOCH, "role": "M3-A"}]}, open(os.path.join(a.out, "choice.json"), "w"), indent=1)
    print("GATE", "PASS" if passed else "FAIL", {f: r["why_not"] for f, r in res.items()})


if __name__ == "__main__":
    main()
