"""test of baseline/m3a_gate.py on synthetic run files (and on the real Job F runs of seeds 0-2, which must reproduce Job F's verdict)"""
import json
import os
import sys

import numpy as np

from baseline import m3a_gate as G


def fake(runs, cell, seeds, pauc, r20, r100, fpr=0.01, auc=0.9):
    os.makedirs(os.path.join(runs, cell), exist_ok=True)
    for s in seeds:
        per = []
        for e in (1, 2, 3):
            j = 0.001 * (s - 7)
            sets = {k: {"det": 0.5, "fpr": 0.003} for k in ("R20", "R100", "A200", "A1000", "IL")}
            sets["R20"]["det"], sets["R100"]["det"], sets["A1000"]["fpr"] = r20 + j, r100 + j, fpr
            # epochs 1 and 2 are deliberately bad: the gate must look at epoch 3 only
            bad = 0.3 if e < 3 else 0.0
            per.append({"epoch": e, "train_loss": 0.1, "val": {"pauc@0.01": pauc + j - bad, "auc": auc, "tpr@0.01": 0.5}, "sets": sets})
        json.dump({"split_hash_asserted": True, "seed": s, "cell": cell, "per_epoch": per}, open(os.path.join(runs, cell, f"seed{s}.json"), "w"))


def run(tmp_path, m3a_r20_f9):
    for fold, r20 in (("r9", m3a_r20_f9), ("r4", 0.70)):
        r = str(tmp_path / fold)
        fake(r, "m3ref", G.SEEDS, 0.50, 0.70, 0.10)
        fake(r, "m3A", G.SEEDS, 0.50, r20, 0.10)
    out = tmp_path / "out"
    sys.argv = ["x", "--runs9", str(tmp_path / "r9"), "--runs4", str(tmp_path / "r4"), "--out", str(out)]
    G.main()
    return json.load(open(out / "gate.json")), out


def test_pass(tmp_path):
    g, out = run(tmp_path, 0.69)                    # 1 point below the reference: within the 2-point margin
    assert g["passed"] and g["epoch"] == 3 and g["seeds"] == list(range(3, 13))
    ch = json.load(open(out / "choice.json"))
    assert ch["final_cells"] == [{"cell": "m3A", "epoch": 3, "role": "M3-A"}]


def test_fail(tmp_path):
    g, out = run(tmp_path, 0.675)                   # 2.5 points below: fails on fold 9 only
    assert not g["passed"] and not g["folds"]["9"]["pass"] and g["folds"]["4"]["pass"]
    assert any("R20" in w for w in g["folds"]["9"]["why_not"])
    assert not (out / "choice.json").exists()


def test_job_f_verdict_reproduced():
    """seeds 0-2 of Job F through the same rule: fold 9 fails on R20 only, fold 4 passes (choice.json of Job F, epoch 3)"""
    root = os.path.join(os.path.dirname(__file__), "..", "..", "results", "append_padding", "selection_runs")
    res = {}
    for f in (9, 4):
        d = os.path.join(root, f"ap_f{f}")
        c, ref = G.load(d, "m3A", G.OLD_SEEDS), G.load(d, "m3ref", G.OLD_SEEDS)
        res[f] = G.eligible(c, ref)
    assert res[4] == (True, [])
    assert not res[9][0] and len(res[9][1]) == 1 and res[9][1][0].startswith("R20 0.454")
