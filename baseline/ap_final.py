"""
JOB F Step 3 driver (results/append_padding/NOTES.md section 5): for ONE chosen cell, in one kernel: train 10 seeds on all January reports, then score the April sets and run the greedy attacks, all with the code of this job.   (OURS)

    python -m baseline.ap_final --cell dAO --epochs 2 --choice baseline/ap_choice.json --out /kaggle/working/out [--ref-natural]

Steps (each skipped if its outputs exist): 1 train (ap_train --final, seeds 0-9; weights `<family>/seed<k>.pt` and April logits `<family>/seed<k>_april.npy` under <out>/final); 2 earlier attack sets (ap_attack);
3 Job E sets (ap_dilscore); 4 white-box prepend greedy, seeds 0-2 (ap_wb); 5 window-level append greedy, seeds 0-2 (ap_wb_append; windowed cells only); with --ref-natural also the natural-order sets of the stored R1-d
(ap_attack --family r1d --sets natural_50_prepend natural_50_insert; needs the weights dataset gs-r1i-w).
"""
import argparse
import os
import subprocess
import sys
import time

from baseline.ap_train import FAMILY


def sh(cmd, log):
    t = time.time()
    print("$", " ".join(cmd), flush=True)
    with open(log, "a") as fh:
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
    print(f"  exit {r.returncode} ({(time.time() - t) / 60:.1f} min)", flush=True)
    if r.returncode:
        print("".join(open(log).readlines()[-12:]), flush=True)
        raise SystemExit(f"step failed: {' '.join(cmd[:6])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", required=True, choices=["m3A", "dA", "dAO"])
    ap.add_argument("--epochs", type=int, required=True)
    ap.add_argument("--choice", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=list(range(10)))
    ap.add_argument("--wb-seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--ref-natural", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="smoke test only")
    a = ap.parse_args()
    py, fam = sys.executable, FAMILY[a.cell]
    out = a.out
    os.makedirs(os.path.join(out, "logs"), exist_ok=True)
    final = os.path.join(out, "final")
    log = lambda n: os.path.join(out, "logs", f"{n}.log")
    t0 = time.time()
    if not all(os.path.exists(os.path.join(final, fam, f"seed{s}.json")) for s in a.seeds):
        sh([py, "-m", "baseline.ap_train", "--fold", "9", "--final", "--units", a.cell, "--seeds"] + [str(s) for s in a.seeds] + ["--epochs", str(a.epochs), "--choice", a.choice, "--out", out, "--tag", "final"] + (["--limit", str(a.limit)] if a.limit else []), log("train"))
    sc = os.path.join(out, "scores")
    lt = ["--limit-test", str(a.limit)] if a.limit else []
    if not any(f.startswith(f"scores_{fam}") for f in (os.listdir(os.path.join(sc, "attack")) if os.path.isdir(os.path.join(sc, "attack")) else [])):
        sh([py, "-m", "baseline.ap_attack", "--plan", "--family", fam, "--search", final, "--out", os.path.join(sc, "attack"), "--seeds"] + [str(s) for s in a.seeds] + lt, log("attack"))
    if not any(f.startswith(f"scores_{fam}") for f in (os.listdir(os.path.join(sc, "dil")) if os.path.isdir(os.path.join(sc, "dil")) else [])):
        sh([py, "-m", "baseline.ap_dilscore", "--plan", "--family", fam, "--search", final, "--out", os.path.join(sc, "dil"), "--seeds"] + [str(s) for s in a.seeds] + lt, log("dil"))
    if not os.path.isdir(os.path.join(sc, "wb_prepend")) or not os.listdir(os.path.join(sc, "wb_prepend")):
        sh([py, "-m", "baseline.ap_wb", "--plan", "--family", fam, "--search", final, "--out", os.path.join(sc, "wb_prepend"), "--seeds"] + [str(s) for s in a.wb_seeds] + (["--n-wb", "8", "--steps", "2", "--limit-test", str(a.limit)] if a.limit else []), log("wb_prepend"))
    if fam != "m3a" and (not os.path.isdir(os.path.join(sc, "wb_append")) or not os.listdir(os.path.join(sc, "wb_append"))):
        sh([py, "-m", "baseline.ap_wb_append", "--plan", "--families", fam, "--search", final, "--out", os.path.join(sc, "wb_append"), "--seeds"] + [str(s) for s in a.wb_seeds] + (["--n-wb", "8", "--steps", "2", "--limit-test", str(a.limit)] if a.limit else []), log("wb_append"))
    if a.ref_natural:
        sh([py, "-m", "baseline.ap_attack", "--plan", "--family", "r1d", "--search", "/kaggle/input", "--out", os.path.join(sc, "attack_ref_r1d"), "--sets", "natural_50_prepend", "natural_50_insert"] + lt, log("attack_ref_r1d"))
    print(f"all steps finished in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
