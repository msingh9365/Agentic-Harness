"""
ABLATIONS: checks that the re-scored comparison cells reproduce the stored attack scores, and the score directory read by the report tools (CPU, scores only).   (OURS)

    python -m baseline.abl_assemble --scores <dir(s) with scores_<model>.npz of baseline/abl_attack.py> --stored-2x2 <nebula-fup-atk3 output: scores_x_{fn,an,fb,ab}.npz> --stored-m3 <nebula-r1-m3score output: scores_m3_first.npz> --out <dir>

Checks (NOTES.md deviation 1): for every comparison model (x_fn, x_an, x_fb, x_ab, m3), seed 0-9 and every set that is also in the stored file, the re-scored array equals the stored array: max abs difference < 1e-4, and the total
token counts of the edits are identical. A model with a failed check is listed in `failed` (STOP.txt is written, its contrasts are not computed). Also the unedited row of every model equals the stored April logits (already asserted by abl_attack).
Writes <out>/scores_<model>.npz (copies of the re-scored arrays) and <out>/checks_rescore.json.
"""
import argparse
import glob
import json
import os
import shutil

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", nargs="+", required=True)
    ap.add_argument("--stored-2x2", required=True)
    ap.add_argument("--stored-m3", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol", type=float, default=1e-4)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = {}
    for d in a.scores:
        for f in glob.glob(os.path.join(d, "scores_*.npz")):
            files[os.path.basename(f)[7:-4]] = f
    stored = {k: os.path.join(a.stored_2x2, f"scores_{k}.npz") for k in ("x_fn", "x_an", "x_fb", "x_ab")}
    stored["m3"] = os.path.join(a.stored_m3, "scores_m3_first.npz")
    res, failed = {}, []
    for k, sp in stored.items():
        n = np.load(files[k])
        s = np.load(sp)
        nn, sn = [str(x) for x in n["names"]], [str(x) for x in s["names"]]
        shared = [x for x in nn if x in sn]
        worst, tot_ok = 0.0, True
        for seed in range(10):
            for x in shared:
                worst = max(worst, float(np.abs(n[f"seed{seed}"][nn.index(x)].astype(np.float64) - s[f"seed{seed}"][sn.index(x)].astype(np.float64)).max()))
        for x in shared:
            tot_ok = tot_ok and bool(np.array_equal(n["tot"][nn.index(x)], s["tot"][sn.index(x)]))
        ok = worst < a.tol and tot_ok
        res[k] = {"shared_sets": shared, "sets_only_in_rescore": [x for x in nn if x not in sn], "max_abs_diff_all_10_seeds": worst, "total_tokens_identical": tot_ok, "pass": ok}
        if not ok:
            failed.append(k)
    json.dump({"tolerance": a.tol, "models": res, "failed": failed}, open(os.path.join(a.out, "checks_rescore.json"), "w"), indent=1)
    for k, f in files.items():
        shutil.copy(f, os.path.join(a.out, f"scores_{k}.npz"))
    print(json.dumps({k: (v["max_abs_diff_all_10_seeds"], v["pass"]) for k, v in res.items()}))
    if failed:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"re-score of the comparison cells {failed} differs from the stored scores by more than {a.tol}: no contrasts for them\n")


if __name__ == "__main__":
    main()
