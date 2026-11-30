"""synthetic test of the pre-registered rule of baseline/r1i_select.py"""
import json
import os

import numpy as np

from baseline import r1i_select as S


def fake_run(root, cfg, vals, seeds=(0, 1, 2)):
    """vals[epoch] = (pauc, auc, r20, r100); same value for every seed unless pauc is a list"""
    d = os.path.join(root, cfg)
    os.makedirs(d, exist_ok=True)
    for i, s in enumerate(seeds):
        per = []
        for e in (1, 2, 3):
            p, auc, r20, r100 = vals[e]
            p = p[i] if isinstance(p, list) else p
            per.append({"epoch": e, "train_loss": 0.1, "val_loss": 0.5, "val": {"pauc@0.01": p, "auc": auc, "tpr@0.01": 0.5}, "R20": r20, "R100": r100, "fa_share_gt8": None, "n_benign_gt8": 5})
        json.dump({"split_hash_asserted": True, "per_epoch": per}, open(os.path.join(d, f"seed{s}.json"), "w"))


def make_ref(root, p=0.58, r20=0.66, r100=0.60):
    ref = {"per_seed": {str(s): {str(e): {"pauc": p, "auc": 0.94, "val_loss": 0.6, "train_loss": 0.06, "R20": r20, "R100": r100, "tpr01": 0.5, "fa_gt8": float("nan"), "n_gt8": 5} for e in (1, 2, 3)} for s in range(5)}}
    return ref


def test_step1_eligibility_and_top2(tmp_path):
    r = str(tmp_path)
    fake_run(r, "b_lr5e-4", {1: (0.50, 0.9, 0.60, 0.55), 2: (0.62, 0.9, 0.66, 0.60), 3: (0.55, 0.9, 0.70, 0.70)})
    fake_run(r, "c_lr1e-3", {1: (0.70, 0.9, 0.50, 0.50), 2: (0.64, 0.9, 0.65, 0.59), 3: (0.60, 0.9, 0.646, 0.581)})     # epoch 1: best pAUC but R guard; epoch 3 is on the margin (0.646 >= 0.64, 0.581 >= 0.58)
    fake_run(r, "d_lr5e-4", {1: (0.60, 0.55, 0.9, 0.9), 2: (0.60, 0.9, 0.639, 0.9), 3: (0.30, 0.9, 0.9, 0.9)})          # epoch 1: collapse guard; epoch 2: R20 just below the margin
    cells, refc, ref_st, top = S.step1(r, make_ref(r), cfgs=["b_lr5e-4", "c_lr1e-3", "d_lr5e-4"])
    assert not cells[("c_lr1e-3", 1)][2] and "R guard" in cells[("c_lr1e-3", 1)][3]
    assert not cells[("d_lr5e-4", 1)][2] and "collapse" in cells[("d_lr5e-4", 1)][3]
    assert not cells[("d_lr5e-4", 2)][2]
    assert cells[("c_lr1e-3", 3)][2]
    assert top == [("c_lr1e-3", 2), ("b_lr5e-4", 2)] or top == [("c_lr1e-3", 2), ("c_lr1e-3", 3)]
    assert top[0] == ("c_lr1e-3", 2)


def test_step2_improvement_needs_both_folds(tmp_path):
    out = str(tmp_path / "o")
    os.makedirs(out)
    r4 = str(tmp_path / "f4")
    step1 = {"reference": {"pauc": 0.58, "R20": 0.66, "R100": 0.60}, "top2": [{"cfg": "c_lr1e-3", "epoch": 2, "mean_pauc": 0.62, "R20": 0.66, "R100": 0.6}]}
    fake_run(r4, "b_lr1e-3", {1: (0.5, 0.9, 0.6, 0.5), 2: (0.58, 0.9, 0.66, 0.60), 3: (0.5, 0.9, 0.6, 0.5)})
    fake_run(r4, "c_lr1e-3", {1: (0.5, 0.9, 0.6, 0.5), 2: (0.595, 0.9, 0.66, 0.60), 3: (0.5, 0.9, 0.6, 0.5)})          # +0.015 on fold 4 < 0.02
    ch = S.write_step2(out, r4, step1)
    assert not ch["improvement"] and ch["best_eligible_cell"]["cfg"] == "c_lr1e-3" and "No variant improves" in ch["result"]
    fake_run(r4, "c_lr1e-3", {1: (0.5, 0.9, 0.6, 0.5), 2: (0.61, 0.9, 0.66, 0.60), 3: (0.5, 0.9, 0.6, 0.5)})           # +0.03
    ch = S.write_step2(out, r4, step1)
    assert ch["improvement"] and ch["chosen"]["cfg"] == "c_lr1e-3"
    fake_run(r4, "c_lr1e-3", {1: (0.5, 0.9, 0.6, 0.5), 2: (0.61, 0.9, 0.60, 0.60), 3: (0.5, 0.9, 0.6, 0.5)})           # R20 0.06 below the fold-4 reference: not eligible
    ch = S.write_step2(out, r4, step1)
    assert not ch["improvement"] and ch["best_eligible_cell"] is None
