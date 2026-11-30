"""
R1-IMPROVE selection (CPU; January validation numbers only; no April file is opened). The rule is section 6 of results/groupsplit/r1_improve/NOTES.md, fixed before any training run.   (OURS)

    python -m baseline.r1i_select --make-ref <dir of the stored r1sel_b run: seed<k>.json> --out results/groupsplit/r1_improve          # ref_r1b_fold9.json (R1-b, lr 1e-3, epoch 2, seeds 0-2, copied unchanged)
    python -m baseline.r1i_select --step 1 --runs <fold-9 run dir (cfg folders)> --out results/groupsplit/r1_improve                  # selection_fold9.md, step1.json (top 2 cells)
    python -m baseline.r1i_select --step 2 --runs <fold-4 run dir> --out results/groupsplit/r1_improve                                # selection_fold4.md, choice.json

Cells = configuration x epoch (1-3), 3 seeds (0, 1, 2) each. Eligible on a fold: no seed with AUC < 0.6, mean R20 >= R20_ref - 0.02 and mean R100 >= R100_ref - 0.02 (ref = R1-b, lr 1e-3, epoch 2, same seeds).
Step 1: top 2 eligible cells by mean fold-9 validation pAUC@1e-2 (ties: lower validation BCE). Step 2: cells eligible on both folds, choice = highest mean of the two fold means; "improvement" only if the chosen cell
beats R1-b by >= 0.02 on both folds.
"""
import argparse
import json
import os

import numpy as np

SEEDS = [0, 1, 2]
EPOCHS = [1, 2, 3]
MARGIN, GAIN = 0.02, 0.02
CFGS_9 = ["b_lr5e-4", "c_lr5e-4", "c_lr1e-3", "d_lr5e-4", "d_lr1e-3"]
KEYS = ("pauc", "auc", "val_loss", "train_loss", "R20", "R100", "tpr01", "fa_gt8", "n_gt8")


def rec_of(r):
    return {"pauc": r["val"]["pauc@0.01"], "auc": r["val"]["auc"], "val_loss": r["val_loss"], "train_loss": r["train_loss"], "R20": r["R20"], "R100": r["R100"], "tpr01": r["val"]["tpr@0.01"],
            "fa_gt8": (np.nan if r.get("fa_share_gt8") is None else r["fa_share_gt8"]), "n_gt8": r.get("n_benign_gt8", 0)}


def load_cfg(runs, cfg, seeds=SEEDS):
    """{epoch: {metric: array over seeds}}"""
    out = {e: {k: [] for k in KEYS} for e in EPOCHS}
    for s in seeds:
        r = json.load(open(os.path.join(runs, cfg, f"seed{s}.json")))
        assert r["split_hash_asserted"] and len(r["per_epoch"]) == len(EPOCHS), (cfg, s)
        for rec in r["per_epoch"]:
            for k, v in rec_of(rec).items():
                out[rec["epoch"]][k].append(v)
    return {e: {k: np.array(v, dtype=float) for k, v in d.items()} for e, d in out.items()}


def make_ref(src, out):
    """R1-b (lr 1e-3, epoch 2) from the stored r1sel_b run: seeds 0-2 (the reference of the rule) and 0-4 (context)"""
    ref = {"source": "kernel msingh9365/nebula-r1-sel-b, tag r1sel_b (NOTES 30.12), numbers copied unchanged", "per_seed": {}}
    for s in range(5):
        r = json.load(open(os.path.join(src, f"seed{s}.json")))
        assert r["mode"] == "select" and r["variant"] == "b" and r["recipe"]["lr"] == 1e-3
        ref["per_seed"][str(s)] = {str(rec["epoch"]): rec_of(rec) for rec in r["per_epoch"]}
    os.makedirs(out, exist_ok=True)
    json.dump(ref, open(os.path.join(out, "ref_r1b_fold9.json"), "w"), indent=1)
    return ref


def ref_from_json(ref, seeds=SEEDS):
    return {e: {k: np.array([ref["per_seed"][str(s)][str(e)][k] for s in seeds], dtype=float) for k in KEYS} for e in EPOCHS}


def stats(c):
    return {"pauc": float(c["pauc"].mean()), "sd": float(c["pauc"].std(ddof=1)), "min_auc": float(c["auc"].min()), "val_loss": float(c["val_loss"].mean()), "train_loss": float(c["train_loss"].mean()),
            "R20": float(c["R20"].mean()), "R100": float(c["R100"].mean()), "tpr01": float(c["tpr01"].mean()), "fa_gt8": float(np.nanmean(c["fa_gt8"])) if np.isfinite(c["fa_gt8"]).any() else None, "n_gt8": int(c["n_gt8"].max())}


def eligible(st, ref_st):
    if st["min_auc"] < 0.6:
        return False, "collapse guard (a seed with validation AUC < 0.6)"
    if st["R20"] < ref_st["R20"] - MARGIN or st["R100"] < ref_st["R100"] - MARGIN:
        return False, f"R guard (ref R20 {ref_st['R20']:.3f}, R100 {ref_st['R100']:.3f}; margin {MARGIN})"
    return True, "eligible"


def table(cells, ref_cells, ref_st, ref_name, top=()):
    L = ["| configuration | epoch | val pAUC@1e-2 (mean ± SD) | paired diff to R1-b (seeds up/3) | AUC (min) | TPR@1e-2 | val BCE | train loss | R20 | R100 | FA share > 8 windows (n benign) | status |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (cfg, e), (st, c, ok, why) in sorted(cells.items()):
        d = c["pauc"] - ref_cells["pauc"]
        fa = "n/a" if st["fa_gt8"] is None else f"{100 * st['fa_gt8']:.1f}% ({st['n_gt8']})"
        status = why if not ok else ("**top 2**" if (cfg, e) in top else "eligible")
        L.append(f"| {cfg} | {e} | {st['pauc']:.4f} ± {st['sd']:.4f} | {d.mean():+.4f} ({int((d > 0).sum())}/{len(d)}) | {st['min_auc']:.4f} | {st['tpr01']:.3f} | {st['val_loss']:.3f} | {st['train_loss']:.3f} | {st['R20']:.3f} | {st['R100']:.3f} | {fa} | {status} |")
    L.append(f"| **{ref_name} (reference)** | 2 | {ref_st['pauc']:.4f} ± {ref_st['sd']:.4f} | - | {ref_st['min_auc']:.4f} | {ref_st['tpr01']:.3f} | {ref_st['val_loss']:.3f} | {ref_st['train_loss']:.3f} | {ref_st['R20']:.3f} | {ref_st['R100']:.3f} | n/a | reference |")
    return L


def step1(runs, ref, cfgs=CFGS_9):
    refc = ref_from_json(ref)
    ref_st = stats(refc[2])
    cells = {}
    for cfg in cfgs:
        if not os.path.exists(os.path.join(runs, cfg)):
            continue
        d = load_cfg(runs, cfg)
        for e in EPOCHS:
            st = stats(d[e])
            ok, why = eligible(st, ref_st)
            cells[(cfg, e)] = (st, d[e], ok, why)
    elig = [k for k, v in cells.items() if v[2]]
    top = sorted(elig, key=lambda k: (-cells[k][0]["pauc"], cells[k][0]["val_loss"]))[:2]
    return cells, refc, ref_st, top


def step2(runs4, step1_json, ref4_runs=None):
    """fold 4: the (at most 2) cells of step 1 and the reference R1-b (b_lr1e-3, epoch 2) trained on fold 4"""
    refc = load_cfg(runs4, "b_lr1e-3")
    ref_st = stats(refc[2])
    cells = {}
    for cell in step1_json["top2"]:
        cfg, e = cell["cfg"], cell["epoch"]
        d = load_cfg(runs4, cfg)
        st = stats(d[e])
        ok, why = eligible(st, ref_st)
        cells[(cfg, e)] = (st, d[e], ok, why)
    return cells, refc, ref_st


def write_step1(out, runs, ref):
    cells, refc, ref_st, top = step1(runs, ref)
    ref5 = stats({k: np.array([ref["per_seed"][str(s)]["2"][k] for s in range(5)], dtype=float) for k in KEYS})
    L = ["### Step 1: selection on January fold 9 (66,580 train / 8,718 validation; seeds 0, 1, 2; NO April)", "",
         "Reference = R1-b (variant b, lr 1e-3, epoch 2), stored runs of seeds 0, 1, 2 (copied unchanged; not retrained). Eligible = no seed with AUC < 0.6, mean R20 >= R20_ref - 0.02, mean R100 >= R100_ref - 0.02. "
         f"Reference numbers (3 seeds): pAUC {ref_st['pauc']:.4f}, R20 {ref_st['R20']:.3f}, R100 {ref_st['R100']:.3f}; for context the 5-seed R1-b of `selection_tables.md`: pAUC {ref5['pauc']:.4f}, R20 {ref5['R20']:.3f}, R100 {ref5['R100']:.3f}. "
         "The 'FA share > 8 windows' column rests on a handful of benign reports (see the count) and is NOT used for any choice.", ""]
    L += table(cells, refc[2], ref_st, "R1-b lr 1e-3, 3 seeds", top)
    L += ["", "Top 2 eligible cells by mean validation pAUC@1e-2: " + (", ".join(f"**{c} epoch {e}**" for c, e in top) if top else "none eligible: result = no variant improves on R1-b; Step 2 and Step 3 are NOT run."), ""]
    open(os.path.join(out, "selection_fold9.md"), "w").write("\n".join(L) + "\n")
    js = {"fold": 9, "reference": {k: ref_st[k] for k in ("pauc", "R20", "R100")}, "top2": [{"cfg": c, "epoch": e, "mean_pauc": cells[(c, e)][0]["pauc"], "R20": cells[(c, e)][0]["R20"], "R100": cells[(c, e)][0]["R100"]} for c, e in top],
          "cells": {f"{c}_epoch{e}": {**v[0], "eligible": v[2], "why": v[3]} for (c, e), v in cells.items()}}
    json.dump(js, open(os.path.join(out, "step1.json"), "w"), indent=1)
    print("\n".join(L))
    return js


def write_step2(out, runs4, step1_json):
    cells, refc, ref_st = step2(runs4, step1_json)
    L = ["### Step 2: confirmation on January fold 4 (67,831 train / 7,467 validation; seeds 0, 1, 2; NO April)", "",
         f"Reference = R1-b (lr 1e-3, epoch 2) trained on fold 4 with the same code: pAUC {ref_st['pauc']:.4f} ± {ref_st['sd']:.4f}, R20 {ref_st['R20']:.3f}, R100 {ref_st['R100']:.3f}. Only the cells chosen in Step 1 count for the decision; the other epochs of the same runs are shown in `epochs_fold4.md` for context.", ""]
    L += table(cells, refc[2], ref_st, "R1-b lr 1e-3, 3 seeds", ())
    both = []
    for cell in step1_json["top2"]:
        k = (cell["cfg"], cell["epoch"])
        st4, c4, ok4, why4 = cells[k]
        p9, p4 = cell["mean_pauc"], st4["pauc"]
        ok9 = True                                                                    # a top-2 cell is eligible on fold 9 by construction
        d9, d4 = p9 - step1_json["reference"]["pauc"], p4 - ref_st["pauc"]
        both.append({"cfg": k[0], "epoch": k[1], "eligible_fold9": ok9, "eligible_fold4": ok4, "why_fold4": why4, "pauc9": p9, "pauc4": p4, "mean_pauc": (p9 + p4) / 2, "gain9": d9, "gain4": d4})
    elig = [b for b in both if b["eligible_fold9"] and b["eligible_fold4"]]
    chosen = max(elig, key=lambda b: b["mean_pauc"]) if elig else None
    improvement = bool(chosen and chosen["gain9"] >= GAIN and chosen["gain4"] >= GAIN)
    L += ["", "| cell | eligible fold 9 | eligible fold 4 | pAUC fold 9 | pAUC fold 4 | mean | gain over R1-b fold 9 | gain over R1-b fold 4 |", "|---|---|---|---|---|---|---|---|"]
    for b in both:
        L.append(f"| {b['cfg']} epoch {b['epoch']} | {b['eligible_fold9']} | {b['eligible_fold4']} | {b['pauc9']:.4f} | {b['pauc4']:.4f} | {b['mean_pauc']:.4f} | {b['gain9']:+.4f} | {b['gain4']:+.4f} |")
    if improvement:
        res = f"**Improvement found: {chosen['cfg']} epoch {chosen['epoch']}** (gain over R1-b {chosen['gain9']:+.4f} on fold 9 and {chosen['gain4']:+.4f} on fold 4, both >= {GAIN}). Step 3 may run."
    elif chosen:
        res = f"**No variant improves on R1-b.** Best cell eligible on both folds: {chosen['cfg']} epoch {chosen['epoch']}, but its gain over R1-b is {chosen['gain9']:+.4f} (fold 9) and {chosen['gain4']:+.4f} (fold 4); both must be >= {GAIN}. Step 3 is NOT run."
    else:
        res = "**No variant improves on R1-b.** No cell is eligible on both folds. Step 3 is NOT run."
    L += ["", res, ""]
    open(os.path.join(out, "selection_fold4.md"), "w").write("\n".join(L) + "\n")
    E = ["### Fold 4, every epoch of the trained configurations (context only; the decision uses the pre-registered cells of selection_fold4.md)", "",
         "| configuration | epoch | val pAUC@1e-2 (mean ± SD) | per-seed pAUC | AUC (min) | TPR@1e-2 | R20 | R100 |", "|---|---|---|---|---|---|---|---|"]
    for cfg in sorted({c["cfg"] for c in step1_json["top2"]} | {"b_lr1e-3"}):
        d = load_cfg(runs4, cfg)
        for e in EPOCHS:
            st = stats(d[e])
            E.append(f"| {cfg} | {e} | {st['pauc']:.4f} ± {st['sd']:.4f} | {', '.join(f'{v:.3f}' for v in d[e]['pauc'])} | {st['min_auc']:.4f} | {st['tpr01']:.3f} | {st['R20']:.3f} | {st['R100']:.3f} |")
    open(os.path.join(out, "epochs_fold4.md"), "w").write("\n".join(E) + "\n")
    ch = {"rule": "NOTES.md section 6", "improvement": improvement, "chosen": chosen if improvement else None, "best_eligible_cell": chosen, "candidates": both,
          "reference": {"fold9": step1_json["reference"], "fold4": {k: ref_st[k] for k in ("pauc", "R20", "R100")}}, "result": res.replace("**", ""), "step3_run": improvement}
    json.dump(ch, open(os.path.join(out, "choice.json"), "w"), indent=1)
    print("\n".join(L))
    return ch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-ref", default=None)
    ap.add_argument("--step", type=int, default=0, choices=[0, 1, 2])
    ap.add_argument("--runs", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.make_ref:
        make_ref(a.make_ref, a.out)
    if a.step == 1:
        write_step1(a.out, a.runs, json.load(open(os.path.join(a.out, "ref_r1b_fold9.json"))))
    if a.step == 2:
        write_step2(a.out, a.runs, json.load(open(os.path.join(a.out, "step1.json"))))


if __name__ == "__main__":
    main()
