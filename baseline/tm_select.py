"""
M3-T selection (results/timeline_model/NOTES.md section 4; January validation numbers only; no April file is opened).   (OURS)

    python -m baseline.tm_select --runs9 <dir tm_f9/> --runs4 <dir tm_f4/> --stored9 results/groupsplit/r1_improve/runs_fold9/m3init --out results/timeline_model

Cells = (representation t1 / t2, lr 5e-4 / 1e-3, epoch 1-3), seeds 0-2, folds 9 and 4. Reference R0 = lr 1e-3, EPOCH 3, mean over seeds 0-2 per fold; fold 9 = the stored runs `r1_improve/runs_fold9/m3init` (the re-run of this job must agree
within 0.005 pAUC and 1e-2 logit: determinism check, STOP otherwise), fold 4 = trained by this job. A cell is eligible if no seed has validation AUC < 0.6 on either fold and, on BOTH folds, mean R20 >= R0 mean R20 - 0.02 and mean R100 >=
R0 mean R100 - 0.02. For each representation the choice = the eligible cell with the highest validation pAUC@1e-2 averaged over the two fold means (ties: fewer epochs, then the higher lr). Writes selection_fold9.md, selection_fold4.md, choice.json.
"""
import argparse
import json
import os

import numpy as np

REPRS = ["t1", "t2"]
LRS = [5e-4, 1e-3]
EPOCHS = [1, 2, 3]
SEEDS = [0, 1, 2]
MARGIN = 0.02
KEYS = ("pauc", "auc", "tpr01", "val_loss", "train_loss", "R20", "R100")


def rec_of(r):
    return {"pauc": r["val"]["pauc@0.01"], "auc": r["val"]["auc"], "tpr01": r["val"]["tpr@0.01"], "val_loss": r["val_loss"], "train_loss": r["train_loss"], "R20": r["R20"], "R100": r["R100"]}


def load_runs(root, rp, lr, tag=None):
    """{epoch: {metric: array over seeds}}"""
    out = {e: {k: [] for k in KEYS} for e in EPOCHS}
    for s in SEEDS:
        r = json.load(open(os.path.join(root, rp, f"lr{lr:g}", f"seed{s}.json")))
        assert r["split_hash_asserted"] and len(r["per_epoch"]) == 3, (rp, lr, s)
        for rec in r["per_epoch"]:
            for k, v in rec_of(rec).items():
                out[rec["epoch"]][k].append(v)
    return {e: {k: np.array(v, dtype=float) for k, v in d.items()} for e, d in out.items()}


def load_stored(stored):
    out = {e: {k: [] for k in KEYS} for e in EPOCHS}
    for s in SEEDS:
        r = json.load(open(os.path.join(stored, f"seed{s}.json")))
        for rec in r["per_epoch"]:
            for k, v in rec_of(rec).items():
                out[rec["epoch"]][k].append(v)
    return {e: {k: np.array(v, dtype=float) for k, v in d.items()} for e, d in out.items()}


def stats(c):
    return {"pauc": float(c["pauc"].mean()), "sd": float(c["pauc"].std(ddof=1)), "min_auc": float(c["auc"].min()), "tpr01": float(c["tpr01"].mean()), "val_loss": float(c["val_loss"].mean()), "train_loss": float(c["train_loss"].mean()),
            "R20": float(c["R20"].mean()), "R100": float(c["R100"].mean())}


def decide(cells, ref):
    """cells: {(repr, lr, epoch): {fold: stats}}, ref: {fold: stats of R0 lr 1e-3 epoch 3} -> (info per cell, choice per repr)"""
    info = {}
    for k, st in cells.items():
        why = None
        for f in (9, 4):
            if st[f]["min_auc"] < 0.6:
                why = f"collapse guard (a seed with validation AUC < 0.6 on fold {f})"
        if why is None:
            for f in (9, 4):
                if st[f]["R20"] < ref[f]["R20"] - MARGIN or st[f]["R100"] < ref[f]["R100"] - MARGIN:
                    why = f"robustness guard on fold {f} (R0 R20 {ref[f]['R20']:.3f}, R100 {ref[f]['R100']:.3f}; margin {MARGIN})"
                    break
        info[k] = {"eligible": why is None, "why": why or "eligible", "mean_pauc": (st[9]["pauc"] + st[4]["pauc"]) / 2}
    choice = {}
    for rp in REPRS:
        el = [k for k in info if k[0] == rp and info[k]["eligible"]]
        choice[rp] = min(el, key=lambda k: (-info[k]["mean_pauc"], k[2], -k[1])) if el else None
    return info, choice


def table(cells, ref, fold, choice):
    L = ["| representation | lr | epoch | val pAUC@1e-2 (mean ± SD) | AUC (min) | TPR@1e-2 | val BCE | train loss | R20 | R100 | status |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(cells):
        st = cells[k][fold]
        L.append(f"| {k[0].upper()} | {k[1]:g} | {k[2]} | {st['pauc']:.4f} ± {st['sd']:.4f} | {st['min_auc']:.4f} | {st['tpr01']:.3f} | {st['val_loss']:.3f} | {st['train_loss']:.3f} | {st['R20']:.3f} | {st['R100']:.3f} | {'**CHOSEN**' if choice.get(k[0]) == k else ''} |")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs9", required=True)
    ap.add_argument("--runs4", required=True)
    ap.add_argument("--stored9", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = {9: a.runs9, 4: a.runs4}
    R0 = {9: load_stored(a.stored9), 4: load_runs(a.runs4, "r0", 1e-3)}
    rerun9 = load_runs(a.runs9, "r0", 1e-3)
    dp = max(float(np.abs(rerun9[e]["pauc"] - R0[9][e]["pauc"]).max()) for e in EPOCHS)
    dl = 0.0
    for s in SEEDS:
        for e in EPOCHS:
            z1 = np.load(os.path.join(a.stored9, f"seed{s}_epoch{e}_val_logits.npy"))
            z2 = np.load(os.path.join(a.runs9, "r0", "lr0.001", f"seed{s}_epoch{e}_val_logits.npy"))
            dl = max(dl, float(np.abs(z1.astype(np.float64) - z2.astype(np.float64)).max()))
    det = {"max_abs_diff_pauc": dp, "max_abs_diff_val_logit": dl, "pass": bool(dp <= 0.005 and dl <= 1e-2)}
    os.makedirs(a.out, exist_ok=True)
    json.dump(det, open(os.path.join(a.out, "checks_r0_determinism.json"), "w"), indent=1)
    if not det["pass"]:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"R0 fold-9 re-run differs from the stored runs: {det}\n")
        raise SystemExit("STOP: determinism check failed")
    ref = {f: stats(R0[f][3]) for f in (9, 4)}
    cells = {}
    for rp in REPRS:
        for lr in LRS:
            d = {f: load_runs(runs[f], rp, lr) for f in (9, 4)}
            for e in EPOCHS:
                cells[(rp, lr, e)] = {f: stats(d[f][e]) for f in (9, 4)}
    info, choice = decide(cells, ref)
    for f in (9, 4):
        L = [f"### Selection on January fold {f} ({'66,580 train / 8,718 validation' if f == 9 else '67,831 train / 7,467 validation'}; seeds 0, 1, 2; NO April)", "",
             f"Reference R0 (M3 recipe on R0, lr 1e-3, epoch 3, 3 seeds): pAUC {ref[f]['pauc']:.4f}, R20 {ref[f]['R20']:.3f}, R100 {ref[f]['R100']:.3f}. A cell is eligible if, on BOTH folds, mean R20 and mean R100 are not more than {MARGIN} below R0's. "
             + ("R0 fold 9 = the stored runs of `r1_improve/runs_fold9/m3init`; the re-run of this job agrees (max pAUC difference " + f"{dp:.4f}, max validation-logit difference {dl:.4f}). " if f == 9 else "R0 fold 4 = trained by this job. ") + "", ""]
        L += table(cells, ref, f, choice)
        L += ["", "R0 per epoch (lr 1e-3): " + "; ".join(f"epoch {e}: pAUC {stats(R0[f][e])['pauc']:.4f}, R20 {stats(R0[f][e])['R20']:.3f}, R100 {stats(R0[f][e])['R100']:.3f}" for e in EPOCHS), ""]
        if f == 4:
            L += ["### Eligibility and choice (both folds)", "", "| representation | lr | epoch | mean pAUC over the two folds | eligible | reason |", "|---|---|---|---|---|---|"]
            for k in sorted(cells):
                L.append(f"| {k[0].upper()} | {k[1]:g} | {k[2]} | {info[k]['mean_pauc']:.4f} | {info[k]['eligible']} | {info[k]['why']} |")
            L += [""] + [f"**{rp.upper()}: " + (f"chosen lr {choice[rp][1]:g}, epoch {choice[rp][2]}**" if choice[rp] else "no eligible cell: no final step for this representation**") for rp in REPRS] + [""]
        open(os.path.join(a.out, f"selection_fold{f}.md"), "w").write("\n".join(L) + "\n")
    res = {"rule": "NOTES.md section 4", "reference_R0": {str(f): ref[f] for f in ref}, "r0_determinism_check": det,
           "choice": {rp: ({"lr": choice[rp][1], "epochs": choice[rp][2], "mean_pauc": info[choice[rp]]["mean_pauc"], "fold9": cells[choice[rp]][9], "fold4": cells[choice[rp]][4]} if choice[rp] else None) for rp in REPRS},
           "cells": {f"{k[0]}_lr{k[1]:g}_epoch{k[2]}": {"eligible": info[k]["eligible"], "why": info[k]["why"], "mean_pauc": info[k]["mean_pauc"], "fold9": cells[k][9], "fold4": cells[k][4]} for k in cells}}
    json.dump(res, open(os.path.join(a.out, "choice.json"), "w"), indent=1)
    print(open(os.path.join(a.out, "selection_fold4.md")).read())


if __name__ == "__main__":
    main()
