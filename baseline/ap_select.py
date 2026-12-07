"""
JOB F selection (CPU; January validation numbers only; no April file is opened). The rule is section 4 of results/append_padding/NOTES.md, fixed before any training run.   (OURS)

    python -m baseline.ap_select --runs9 <fold-9 run dir (cell folders)> --runs4 <fold-4 run dir> --out results/append_padding [--second-ok yes|no]

Cells: M3-A (m3A) vs M3 (m3ref, reference epoch 3); R1d-A (dA) and R1d-AO (dAO) vs R1-d (dref, reference epoch 2); epochs 1-3, seeds 0-2, folds 9 and 4.
Eligible (BOTH folds): no seed with AUC < 0.6; mean pAUC@1e-2 >= ref - 0.02; mean R20 and R100 detection >= ref - 0.02; mean padded-benign FPR on A1000 <= 2 %.
Choice per cell = eligible epoch with the highest mean (over the two folds) A1000 detection (ties: higher pAUC, lower epoch). R1d-A vs R1d-AO: the better chosen epoch goes to Step 3, the other also if eligible and --second-ok yes (budget, written in STATUS.md).
Writes selection_fold9.md, selection_fold4.md, choice.json.
"""
import argparse
import json
import os

import numpy as np

SEEDS, EPOCHS = [0, 1, 2], [1, 2, 3]
MARGIN, FPR_MAX, AUC_MIN = 0.02, 0.02, 0.6
FAMILIES = {"m3": dict(ref="m3ref", ref_epoch=3, cells=["m3A"], name="M3"), "r1d": dict(ref="dref", ref_epoch=2, cells=["dA", "dAO"], name="R1-d")}
DISP = {"m3ref": "M3", "m3A": "M3-A", "dref": "R1-d", "dA": "R1d-A", "dAO": "R1d-AO"}
KEYS = ["pauc", "auc", "tpr01", "train_loss", "R20", "R100", "A200", "A1000", "IL", "fpr_R100", "fpr_A1000", "fpr_IL"]


def rec_of(r):
    s = r["sets"]
    return {"pauc": r["val"]["pauc@0.01"], "auc": r["val"]["auc"], "tpr01": r["val"]["tpr@0.01"], "train_loss": r["train_loss"], "R20": s["R20"]["det"], "R100": s["R100"]["det"], "A200": s["A200"]["det"],
            "A1000": s["A1000"]["det"], "IL": s["IL"]["det"], "fpr_R100": s["R100"]["fpr"], "fpr_A1000": s["A1000"]["fpr"], "fpr_IL": s["IL"]["fpr"]}


def load_cell(runs, cell):
    """{epoch: {metric: array over seeds}}"""
    out = {e: {k: [] for k in KEYS} for e in EPOCHS}
    for s in SEEDS:
        r = json.load(open(os.path.join(runs, cell, f"seed{s}.json")))
        assert r["split_hash_asserted"] and len(r["per_epoch"]) == len(EPOCHS), (cell, s)
        for rec in r["per_epoch"]:
            for k, v in rec_of(rec).items():
                out[rec["epoch"]][k].append(v)
    return {e: {k: np.array(v, dtype=float) for k, v in d.items()} for e, d in out.items()}


def eligible(c, ref):
    """(ok, reasons) of one cell-epoch against the reference arrays of one fold"""
    why = []
    if c["auc"].min() < AUC_MIN:
        why.append(f"collapse (min AUC {c['auc'].min():.3f})")
    if c["pauc"].mean() < ref["pauc"].mean() - MARGIN:
        why.append(f"pAUC {c['pauc'].mean():.3f} < ref {ref['pauc'].mean():.3f} - 0.02")
    for k in ("R20", "R100"):
        if c[k].mean() < ref[k].mean() - MARGIN:
            why.append(f"{k} {c[k].mean():.3f} < ref {ref[k].mean():.3f} - 0.02")
    if c["fpr_A1000"].mean() > FPR_MAX:
        why.append(f"FPR A1000 {c['fpr_A1000'].mean():.3f} > 0.02")
    return (not why), why


def fold_md(fold, data, refs):
    L = [f"# Selection, January fold {fold} (validation only, seeds 0-2; no April number)", "",
         "Detection = share of validation malware above the validation clean 1 % threshold of the same model, epoch and seed. FPR = share of validation benign above that threshold after the same edit. Mean over 3 seeds (SD in brackets for pAUC). "
         "Reference epochs: M3 3, R1-d 2 (rows marked *).", "",
         "| cell | epoch | pAUC@1e-2 (SD) | AUC min | TPR@1e-2 | R20 | R100 | A200 | A1000 | IL | FPR R100 | FPR A1000 | FPR IL | train loss |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for fam in FAMILIES.values():
        for cell in [fam["ref"]] + fam["cells"]:
            for e in EPOCHS:
                c = data[cell][e]
                star = "*" if cell == fam["ref"] and e == fam["ref_epoch"] else ""
                L.append(f"| {DISP[cell]}{star} | {e} | {c['pauc'].mean():.3f} ({c['pauc'].std(ddof=1):.3f}) | {c['auc'].min():.3f} | {c['tpr01'].mean():.3f} | {c['R20'].mean():.3f} | {c['R100'].mean():.3f} | {c['A200'].mean():.3f} | "
                         f"{c['A1000'].mean():.3f} | {c['IL'].mean():.3f} | {c['fpr_R100'].mean():.3f} | {c['fpr_A1000'].mean():.4f} | {c['fpr_IL'].mean():.4f} | {c['train_loss'].mean():.3f} |")
    L += ["", "## Paired differences to the reference (same seed; cell at epoch e minus the reference at its reference epoch), mean (min .. max over the 3 seeds), in points", "",
          "| cell | epoch | d pAUC | d R100 | d A1000 | d IL |", "|---|---|---|---|---|---|"]
    for fam in FAMILIES.values():
        ref = data[fam["ref"]][fam["ref_epoch"]]
        for cell in fam["cells"]:
            for e in EPOCHS:
                c = data[cell][e]
                f = lambda k: (lambda d: f"{100 * d.mean():+.1f} ({100 * d.min():+.1f} .. {100 * d.max():+.1f})")(c[k] - ref[k])
                L.append(f"| {DISP[cell]} | {e} | {f('pauc')} | {f('R100')} | {f('A1000')} | {f('IL')} |")
    return "\n".join(L) + "\n"


def repro_md(stored, runs, fold):
    """reproducibility of the retrained references against the stored runs of R1-improve (clean pAUC@1e-2, R20, R100 per seed and epoch; context, not binding)"""
    L = [f"## Fold {fold}: retrained R1-d (dref) against the stored R1-improve run `d_lr1e-3`", "", "| seed | epoch | pAUC stored | pAUC retrained | R20 stored | R20 retrained | R100 stored | R100 retrained |", "|---|---|---|---|---|---|---|---|"]
    for s in SEEDS:
        old = json.load(open(os.path.join(stored, "d_lr1e-3", f"seed{s}.json")))["per_epoch"]
        new = json.load(open(os.path.join(runs, "dref", f"seed{s}.json")))["per_epoch"]
        for o, n in zip(old, new):
            L.append(f"| {s} | {o['epoch']} | {o['val']['pauc@0.01']:.3f} | {n['val']['pauc@0.01']:.3f} | {o['R20']:.3f} | {n['R20']:.3f} | {o['R100']:.3f} | {n['R100']:.3f} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stored9", default=None)
    ap.add_argument("--stored4", default=None)
    ap.add_argument("--runs9", required=True)
    ap.add_argument("--runs4", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--second-ok", default="no", choices=["yes", "no"])
    a = ap.parse_args()
    cells = ["m3ref", "m3A", "dref", "dA", "dAO"]
    D = {9: {c: load_cell(a.runs9, c) for c in cells}, 4: {c: load_cell(a.runs4, c) for c in cells}}
    os.makedirs(a.out, exist_ok=True)
    for f in (9, 4):
        open(os.path.join(a.out, f"selection_fold{f}.md"), "w").write(fold_md(f, D[f], None))
    if a.stored9 and a.stored4:
        open(os.path.join(a.out, "reproducibility_refs.md"), "w").write("# Reproducibility of the retrained references (context only)\n\n" + repro_md(a.stored9, a.runs9, 9) + "\n" + repro_md(a.stored4, a.runs4, 4))
    choice = {"rule": "NOTES.md section 4", "second_windowed_cell_allowed_by_budget": a.second_ok == "yes", "families": {}, "final_cells": []}
    for fk, fam in FAMILIES.items():
        for cell in fam["cells"]:
            cands = []
            for e in EPOCHS:
                ok, why = {}, {}
                for f in (9, 4):
                    ok[f], why[f] = eligible(D[f][cell][e], D[f][fam["ref"]][fam["ref_epoch"]])
                cand = {"cell": cell, "epoch": e, "eligible": bool(ok[9] and ok[4]), "why_not": {str(f): why[f] for f in (9, 4)},
                        "A1000_det": {str(f): float(D[f][cell][e]["A1000"].mean()) for f in (9, 4)}, "pauc": {str(f): float(D[f][cell][e]["pauc"].mean()) for f in (9, 4)}}
                cand["mean_A1000"] = float(np.mean([cand["A1000_det"]["9"], cand["A1000_det"]["4"]]))
                cand["mean_pauc"] = float(np.mean([cand["pauc"]["9"], cand["pauc"]["4"]]))
                cands.append(cand)
            el = [c for c in cands if c["eligible"]]
            best = sorted(el, key=lambda c: (-round(c["mean_A1000"], 12), -round(c["mean_pauc"], 12), c["epoch"]))[0] if el else None
            choice["families"][cell] = {"reference": fam["ref"], "reference_epoch": fam["ref_epoch"], "candidates": cands, "chosen": best,
                                        "status": "eligible epoch chosen" if best else "no eligible epoch: Step 3 skipped for this cell"}
    m3 = choice["families"]["m3A"]["chosen"]
    if m3:
        choice["final_cells"].append({"cell": "m3A", "epoch": m3["epoch"], "role": "M3-A"})
    w = [(c, choice["families"][c]["chosen"]) for c in ("dA", "dAO") if choice["families"][c]["chosen"]]
    w.sort(key=lambda t: (-round(t[1]["mean_A1000"], 12), -round(t[1]["mean_pauc"], 12), t[0]))
    for i, (c, ch) in enumerate(w):
        if i == 0 or a.second_ok == "yes":
            choice["final_cells"].append({"cell": c, "epoch": ch["epoch"], "role": "better windowed cell" if i == 0 else "second windowed cell (budget allows)"})
        else:
            choice["families"][c]["status"] += "; second windowed cell, not run (budget)"
    json.dump(choice, open(os.path.join(a.out, "choice.json"), "w"), indent=1)
    print(json.dumps({c: (v["chosen"] and {"epoch": v["chosen"]["epoch"], "mean_A1000": round(v["chosen"]["mean_A1000"], 3)}) or "none eligible" for c, v in choice["families"].items()}), "final:", [(c["cell"], c["epoch"]) for c in choice["final_cells"]])


if __name__ == "__main__":
    main()
