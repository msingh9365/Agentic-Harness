"""test of baseline/ap_select.py on synthetic run files"""
import json
import os

import numpy as np

from baseline import ap_select as S


def fake(runs, cell, pauc, r20, r100, a1000, fpr, auc=0.9):
    os.makedirs(os.path.join(runs, cell), exist_ok=True)
    for s in S.SEEDS:
        per = []
        for e in S.EPOCHS:
            f = lambda x: x[e - 1] + 0.001 * s
            sets = {k: {"det": 0.5, "fpr": 0.01} for k in ("R20", "R100", "A200", "A1000", "IL")}
            sets["R20"]["det"], sets["R100"]["det"] = f(r20), f(r100)
            sets["A1000"] = {"det": f(a1000), "fpr": f(fpr)}
            per.append({"epoch": e, "train_loss": 0.1, "val": {"pauc@0.01": f(pauc), "auc": auc, "tpr@0.01": 0.5}, "sets": sets})
        json.dump({"split_hash_asserted": True, "per_epoch": per}, open(os.path.join(runs, cell, f"seed{s}.json"), "w"))


def test_choice(tmp_path):
    for fold in ("r9", "r4"):
        r = str(tmp_path / fold)
        fake(r, "m3ref", [.5, .5, .5], [.7] * 3, [.6] * 3, [.3] * 3, [.01] * 3)
        fake(r, "m3A", [.5, .49, .3], [.7] * 3, [.6] * 3, [.5, .6, .9], [.01, .01, .01])         # epoch 3: pAUC collapses -> not eligible; epoch 2 best among eligible
        fake(r, "dref", [.5] * 3, [.7] * 3, [.6] * 3, [.2] * 3, [.01] * 3)
        fake(r, "dA", [.5] * 3, [.7] * 3, [.6] * 3, [.6, .6, .7], [.03, .03, .01])                 # FPR too high at epochs 1, 2 -> epoch 3
        fake(r, "dAO", [.5] * 3, [.7] * 3, [.6] * 3, [.5, .8, .6], [.01] * 3)                      # epoch 2
    import sys
    sys.argv = ["x", "--runs9", str(tmp_path / "r9"), "--runs4", str(tmp_path / "r4"), "--out", str(tmp_path / "out"), "--second-ok", "no"]
    S.main()
    ch = json.load(open(tmp_path / "out" / "choice.json"))
    assert ch["families"]["m3A"]["chosen"]["epoch"] == 2
    assert ch["families"]["dA"]["chosen"]["epoch"] == 3
    assert ch["families"]["dAO"]["chosen"]["epoch"] == 2
    assert [(c["cell"], c["epoch"]) for c in ch["final_cells"]] == [("m3A", 2), ("dAO", 2)]            # dAO has the higher A1000; dA waits for the budget
    assert (tmp_path / "out" / "selection_fold9.md").exists()
