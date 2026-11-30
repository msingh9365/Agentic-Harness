"""
M3-T selection (results/timeline_model/NOTES.md section 4; January validation only, NO April): the M3 recipe on a representation (R0, T1, T2) for several learning rates, evaluated after every epoch.   (OURS)

    python -m baseline.tm_train --fold 9 --configs r0:1e-3 t1:5e-4 t1:1e-3 t2:5e-4 t2:1e-3 --seeds 0 1 2 --epochs 3 --out out --tag tm_f9        # one process per GPU; the representation folders are found by their repr.txt

The recipe is `baseline/r1i.py: train_m3_init` (balanced padding p 0.5 of the whole call list, the first 512-token window only, the authors' ModelTrainer, AdamW wd 1e-2, clip 0.5, dropout 0.3, batch 96, constant lr, one fit() per
epoch) with the learning rate as a parameter; the store of the representation may hold January rows only. Per epoch: validation pAUC@1e-2 / AUC / TPR@1e-2 / BCE of the first-window logit, R20 and R100
(the fixed validation robustness sets of baseline/r1.py: validation malware with 20 / 100 pool calls prepended, calls taken from the store of the representation), the validation 1% threshold. Writes
<out>/<tag>/lr<lr>/seed<k>.json and the validation logits of every epoch. No weights are stored (the final models are trained by baseline/v2pe.py).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import r1 as R1, r1i
from baseline.r1 import RECIPE, NTR

EXPECT = {9: (66580, 8718), 4: (67831, 7467)}


def find_repr_dir(name, root=None):
    """the dataset folder of a representation: a folder with all.npz whose `repr.txt` says `name` (R0 = the folder with all.npz and no repr.txt, i.e. gs-fix-inputs)"""
    from baseline import common as C
    root = root or C.INPUT_ROOT
    for dp, dn, fn in os.walk(root):
        if "all.npz" in fn and "labels.npz" in fn:
            mark = open(os.path.join(dp, "repr.txt")).read().strip() if "repr.txt" in fn else "r0"
            if mark == name:
                return dp
        if dp[len(root):].count(os.sep) > 6:
            dn[:] = []
    raise FileNotFoundError(f"representation {name} not found under {root}")


def setup(a):
    from baseline import callstore as CS, common as C, groupsplit, inmem_pad
    nb = C.setup_nebula(require_patched=True)
    tokens = a.tokens or find_repr_dir(a.repr)
    y_all = np.load(os.path.join(tokens, "labels.npz"))["y_train"]
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    store = CS.CallStore.load(os.path.join(tokens, "all.npz"))
    ntr = len(y_all)
    assert ntr == NTR and len(store) in (ntr, ntr + 17402), (ntr, len(store))
    sd = a.split_dir or r1i.find_fold(a.fold)
    trn, val = groupsplit.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))                  # asserts the stored hash of THIS fold
    assert (len(trn), len(val)) == EXPECT[a.fold], (len(trn), len(val))
    pool_rows = inmem_pad.pool_rows_of(store, y_all, trn)
    assert not (set(pool_rows.tolist()) & set(val.tolist())), "padding pool must be disjoint from the validation part"
    if a.fold == 9 and not a.limit:
        assert len(pool_rows) == 21507, len(pool_rows)
    pool_n = np.array([store.n_calls(int(r)) for r in pool_rows], dtype=np.int64)
    if a.limit:                                                                         # smoke test only
        rg = np.random.default_rng(0)
        trn, val = np.sort(rg.permutation(trn)[:a.limit]), np.sort(rg.permutation(val)[:max(60, a.limit // 4)])
    Wv, cv_counts = R1.windows_of_rows(store, val)
    xt = np.load(os.path.join(tokens, "variants", "bpe50k_fix", "x_train.npy"), mmap_mode="r")
    st = r1i.first_rows(Wv, cv_counts)
    chk = np.random.default_rng(1).choice(len(val), min(500, len(val)), replace=False)
    bad = [int(i) for i in chk if not np.array_equal(Wv[st[i]].astype(np.int64), np.asarray(xt[int(val[i])]).astype(np.int64))]
    if bad:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"first window != standard 512-token row for {len(bad)} of {len(chk)} validation reports (e.g. rows {bad[:5]})\n")
        raise SystemExit("STOP: windowing check failed")
    rob = {k: R1.val_robust_windows(store, y_all, val, pool_rows, k) for k in (20, 100)}
    return dict(nb=nb, store=store, y_all=y_all, vocab=vocab, trn=trn, val=val, pool_rows=pool_rows, pool_n=pool_n, Wv=Wv, cv_counts=cv_counts, rob=rob, yt=y_all[trn], yv=y_all[val], window_check=int(len(chk)))


def train_cell(S, a, lr, seed, dev):
    from baseline import common as C, cv, pe
    out_dir = os.path.join(a.out, a.tag, a.repr, f"lr{lr:g}")
    os.makedirs(out_dir, exist_ok=True)
    res_path = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(res_path) and not a.force:
        print(f"[{a.tag} lr {lr:g} seed {seed}] already done", flush=True)
        return
    C.set_seed(seed)
    model = pe.build_chunks(len(S["vocab"]), dropout=RECIPE["dropout"], pe_mode="paper", pool_mode="attn")
    trainer = cv.make_trainer(model, dev, "binary", RECIPE["batch"], lr, RECIPE["wd"], clip_grad_norm=RECIPE["clip"])
    log, t0 = [], time.time()
    for ep in range(1, a.epochs + 1):
        te = time.time()
        W, owner = R1.build_epoch(S["store"], S["trn"], seed, ep, S["pool_rows"], S["pool_n"])
        first = np.concatenate([[0], np.cumsum(np.bincount(owner, minlength=len(S["trn"])))[:-1]])
        trainer.fit(W[first].astype(np.int32), S["yt"], epochs=1)
        train_loss = float(np.mean([float(v) for v in trainer.train_losses]))
        del W, owner
        rec, zv = r1i.val_record(model, S, dev, "m3", thr_first=True)
        rec.update({"epoch": ep, "train_loss": train_loss, "seconds_epoch": round(time.time() - te, 1)})
        np.save(os.path.join(out_dir, f"seed{seed}_epoch{ep}_val_logits.npy"), zv.astype(np.float32))
        log.append(rec)
        print(f"[{a.tag} lr {lr:g} seed {seed}] epoch {ep}: train loss {train_loss:.4f} | val pAUC@1e-2 {rec['val']['pauc@0.01']:.3f} AUC {rec['val']['auc']:.4f} TPR@1e-2 {rec['val']['tpr@0.01']:.3f} BCE {rec['val_loss']:.4f} R20 {rec['R20']:.3f} R100 {rec['R100']:.3f} | {rec['seconds_epoch']:.0f}s", flush=True)
    C.dump_json({"tag": a.tag, "repr": a.repr, "fold": a.fold, "lr": lr, "seed": seed, "epochs": a.epochs, "recipe": {**RECIPE, "lr": lr}, "n_train": int(len(S["trn"])), "n_val": int(len(S["val"])), "tokenizer": "bpe50k_fix",
                 "split_hash_asserted": True, "window_check_reports": S["window_check"], "pool_reports": int(len(S["pool_rows"])), "per_epoch": log, "env": C.env_info(), "nebula": S["nb"], "train_seconds": round(time.time() - t0, 1),
                 "april": "no April number computed or stored"}, res_path)


def run_one(a):
    S = setup(a)
    train_cell(S, a, a.lr, a.seed, a.device)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [(c.split(":")[0], float(c.split(":")[1]), s) for c in a.configs for s in a.seeds]
    running, t0 = {}, time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                rp, lr, s = jobs.pop(0)
                lname = f"{a.tag}_{rp}_lr{lr:g}_seed{s}"
                log = open(os.path.join(a.out, "logs", lname + ".log"), "a")
                cmd = [sys.executable, "-m", "baseline.tm_train", "--fold", str(a.fold), "--run", "--repr", rp, "--lr", str(lr), "--seed", str(s), "--epochs", str(a.epochs), "--out", a.out, "--tag", a.tag, "--device", a.device] + \
                      (["--tokens", a.tokens] if a.tokens else []) + (["--limit", str(a.limit)] if a.limit else [])
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), lname, log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {lname}", flush=True)
        for g, (p, name, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {name} exited with {p.returncode}", flush=True)
                print("".join([l for l in open(log.name).readlines() if "epoch" in l or "Error" in l or "STOP" in l][-3:])[-900:], flush=True)
                if p.returncode:
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"{name} failed")
                del running[g]
        time.sleep(5)
    print(f"all runs finished in {(time.time() - t0) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fold", type=int, required=True, choices=[9, 4])
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--configs", nargs="*", default=["r0:1e-3", "t1:5e-4", "t1:1e-3", "t2:5e-4", "t2:1e-3"], help="representation:learning rate")
    ap.add_argument("--repr", default="r0", help="with --run: the representation of this job")
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--run", action="store_true", help="one (lr, seed) in this process")
    ap.add_argument("--limit", type=int, default=0, help="smoke test only")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    return run_one(a) if a.run else plan(a)


if __name__ == "__main__":
    main()
