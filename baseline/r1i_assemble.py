"""
R1-IMPROVE Step 3 (CPU, scores only): assembles the score directory read by gs_attack_report / followups_ci / followups_contrast for M3 (plain first window, rescored on the 13 sets of baseline/r1_attack.py), R1-b and R1-d.   (OURS)

    python -m baseline.r1i_assemble --m3 <dir with scores_m3_first.npz> --r1 <dir(s) with scores_r1.npz> --r1d <dir(s) with scores_r1d.npz> --wb-r1 <dir with wb_r1_seed*.npz> --wb-r1d <dir with wb_r1d_seed*.npz> --out <dir>

Checks written to <out>/assemble_checks.json (assert, tolerance 2e-3): the unedited row of every model equals its stored April logits: M3 = Stage I `f3_test`, R1-b = results/groupsplit/r1/logits_r1.npz, R1-d = results/groupsplit/r1_improve/logits_r1d.npz.
"""
import argparse
import glob
import json
import os
import shutil

import numpy as np

from baseline.r1_assemble import merge_seeds, save

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = list(range(10))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--m3", required=True)
    ap.add_argument("--r1", nargs="+", required=True)
    ap.add_argument("--r1d", nargs="+", required=True)
    ap.add_argument("--wb-r1", nargs="+", default=[])
    ap.add_argument("--wb-r1d", nargs="+", default=[])
    ap.add_argument("--r1d-logits", default=os.path.join(ROOT, "results", "groupsplit", "r1_improve", "logits_r1d.npz"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    n1, t1, m3 = merge_seeds([a.m3], "scores_m3_first.npz")
    nr, tr, r1 = merge_seeds(a.r1, "scores_r1.npz")
    nd, td, r1d = merge_seeds(a.r1d, "scores_r1d.npz")
    assert n1 == nr == nd and len(n1) == 13 and n1[0] == "unedited", (n1, nr, nd)
    assert np.array_equal(t1, tr) and np.array_equal(tr, td), "token totals of the edited reports differ between models (the edits must be identical)"
    sel = list(range(len(n1)))
    save(os.path.join(a.out, "scores_m3.npz"), n1, t1, m3, sel)
    save(os.path.join(a.out, "scores_r1.npz"), nr, tr, r1, sel)
    save(os.path.join(a.out, "scores_r1d.npz"), nd, td, r1d, sel)
    for key, dirs in (("r1", a.wb_r1), ("r1d", a.wb_r1d)):
        for d in dirs:
            for f in glob.glob(os.path.join(d, f"wb_{key}_seed*.npz")):
                shutil.copy(f, a.out)
    ref = {"m3": np.load(os.path.join(ROOT, "results", "groupsplit", "stage_fgh", "stage_i", "logits_fixed_models.npz"))["f3_test"],
           "r1": np.load(os.path.join(ROOT, "results", "groupsplit", "r1", "logits_r1.npz"))["r1_test"], "r1d": np.load(a.r1d_logits)["r1d_test"]}
    chk = {}
    for k, S in (("m3", m3), ("r1", r1), ("r1d", r1d)):
        d = max(float(np.abs(S[f"seed{s}"][0].astype(np.float64) - ref[k][s].astype(np.float64)).max()) for s in SEEDS)
        chk[f"{k}_unedited_vs_stored_april_logits_max_abs_diff"] = d
        assert d < 2e-3, (k, d)
    json.dump(chk, open(os.path.join(a.out, "assemble_checks.json"), "w"), indent=1)
    print(json.dumps(chk))


if __name__ == "__main__":
    main()
