"""
JOB J (results/families/NOTES.md): 8-class family classification with the final M1 / M3 recipes.   (OURS; the training code path is that of baseline/dr_train.py, which reproduces the Stage I final models)

    python -m baseline.fam_train --step S --out out [--seeds 0 1 2 3 4]                 # choice of epoch and class weights: fold-9 training part, 5 epochs, validation logits after every epoch
    python -m baseline.fam_train --step F --out out --choice choice.json [--seeds 0..9]  # final runs on all January at the chosen cell; April logits of 3 sets (clean, random 20 / 100 prepend)
    python -m baseline.fam_train --step S --worker 0 --jobs m1:plain:0 ...              # one worker (used by the plan; also for CPU smoke tests with --limit)

Classes: 0 benign, 1 backdoor, 2 coinminer, 3 dropper, 4 keylogger, 5 ransomware, 6 rat, 7 trojan (labels.npz ym_train / ym_test, asserted by dr_train.setup).
MC-M1 = flatten head, lr 2e-3.  MC-M3 = attention pooling + balanced padding (dr_train.edit_rows: p 0.5, k ~ U{1..50}, prepend / insert 50/50, stream 7000, pool = 21,507 benign reports of the group-split
training part), lr 1e-3.  Both: 8 outputs, cross-entropy (weights: plain = none, balanced = N / (8 n_c) on the run's training rows), AdamW wd 1e-2, batch 96, clip 0.5, dropout 0.3, one fit(epochs=1) per epoch.
Step S output  <out>/S/<model>_<w>/seed<k>.npz (val logits per epoch [5, 8718, 8], val rows) + seed<k>.json (per-epoch macro-F1, per-class F1, unweighted val CE).  No April report is scored in step S.
Step F output  <out>/F/<model>/seed<k>.npz (April logits [3, 17402, 8] for the sets clean, random_20_prepend, random_100_prepend) + seed<k>.pt + seed<k>.json.  Scores only; no edited report is saved.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import dr_train as D

K = 8
LR = {"m1": 2e-3, "m3": 1e-3}
WEIGHTS = ("plain", "balanced")
S_EPOCHS = 5
SETS = [("clean", "none", 0, None), ("random_20_prepend", "random", 20, "prepend"), ("random_100_prepend", "random", 100, "prepend")]
COST = {"m1": 0.65, "m3": 1.2}                      # GPU-minutes per epoch on ~67k reports (Stage B), for the static split over the GPUs


def build_model(S, kind, seed):
    from baseline import common as C, pe
    C.set_seed(seed)
    return pe.build_chunks(len(S["vocab"]), dropout=0.3, pe_mode="paper", pool_mode="flatten" if kind == "m1" else "attn", n_classes=K)


def class_weights(y):
    n = np.bincount(y, minlength=K).astype(np.float64)
    assert (n > 0).all(), n
    return len(y) / (K * n)


def make_trainer(model, dev, lr, w):
    import torch
    from torch.nn import CrossEntropyLoss
    from baseline import cv
    tr = cv.make_trainer(model, dev, "multiclass", 96, lr, 1e-2, clip_grad_norm=0.5)
    assert isinstance(tr.loss_function, CrossEntropyLoss) and tr.n_output_classes == K
    if w is not None:
        tr.loss_function = CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32, device=dev))
    return tr


def predict(model, x, dev, bs=512):
    import torch
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(x), bs):
            out.append(model(torch.from_numpy(np.asarray(x[i:i + bs])).long().to(dev)).float().cpu())
    model.train()
    z = torch.cat(out).numpy().astype(np.float32)
    assert z.shape == (len(x), K), z.shape
    return z


def macro_f1(y, z):
    from sklearn.metrics import f1_score
    p = z.argmax(1)
    return float(f1_score(y, p, average="macro", labels=list(range(K)), zero_division=0)), [float(v) for v in f1_score(y, p, average=None, labels=list(range(K)), zero_division=0)]


def ce(y, z):
    z = z.astype(np.float64)
    m = z.max(1, keepdims=True)
    lse = (m[:, 0] + np.log(np.exp(z - m).sum(1)))
    return float((lse - z[np.arange(len(y)), y]).mean())


def train_epochs(S, kind, w_name, seed, rows, dev, epochs, after_epoch=None):
    """train from scratch on January rows `rows` (store row numbers < NTR) for `epochs` epochs; after_epoch(ep, model) is called after every epoch."""
    assert (np.asarray(rows) < D.NTR).all(), "an April row in a training set"
    y = S["ym_tr"][rows].astype(np.int64)
    w = class_weights(y) if w_name == "balanced" else None
    model = build_model(S, kind, seed).to(dev)
    trainer = make_trainer(model, dev, LR[kind], w)
    X0 = S["x_all"][rows]
    info = {"n_train": int(len(rows)), "class_counts": np.bincount(y, minlength=K).tolist(), "class_weights": (w.round(6).tolist() if w is not None else None), "edited": [], "epoch_seconds": []}
    t0 = time.time()
    for ep in range(1, epochs + 1):
        t1 = time.time()
        if kind == "m3":
            X = X0.copy()
            info["edited"].append(D.edit_rows(S, kind, seed, ep, rows, np.zeros(len(rows), dtype=np.int64), X))
        else:
            X = X0
        trainer.fit(X, y, epochs=1)
        info["epoch_seconds"].append(round(time.time() - t1, 1))
        print(f"    epoch {ep}/{epochs} done ({time.time() - t0:.0f}s)", flush=True)
        if after_epoch:
            after_epoch(ep, model)
    return model, info


# ------------------------------------------------------------------------------------------------ step S
def run_s(S, a, kind, w_name, seed, dev):
    from baseline import common as C
    out = os.path.join(a.out, "S", f"{kind}_{w_name}")
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, f"seed{seed}.json")):
        print(f"[S {kind} {w_name} seed {seed}] already done", flush=True)
        return
    trn, val = S["trn_gs"], S["val_gs"]
    if a.limit:
        rg = np.random.default_rng(0)
        trn, val = np.sort(rg.permutation(trn)[:a.limit]), np.sort(rg.permutation(val)[:max(200, a.limit // 4)])
    yv = S["ym_tr"][val].astype(int)
    zs, recs = [], []

    def after(ep, model):
        z = predict(model, S["x_all"][val], dev)
        f, pc = macro_f1(yv, z)
        zs.append(z)
        recs.append({"epoch": ep, "val_macro_f1": f, "val_f1_per_class": pc, "val_ce": ce(yv, z)})
        print(f"[S {kind} {w_name} seed {seed}] epoch {ep}: val macro-F1 {f:.4f} | val CE {recs[-1]['val_ce']:.4f} | per class {' '.join(f'{v:.2f}' for v in pc)}", flush=True)

    print(f"[S {kind} {w_name} seed {seed}] training reports {len(trn):,}, validation {len(val):,}", flush=True)
    _, info = train_epochs(S, kind, w_name, seed, trn, dev, S_EPOCHS, after)
    np.savez_compressed(os.path.join(out, f"seed{seed}.npz"), z_val=np.stack(zs).astype(np.float32), val_rows=val.astype(np.int64))
    C.dump_json({"step": "S", "model": kind, "weights": w_name, "seed": seed, "lr": LR[kind], "epochs": S_EPOCHS, "split": "group-split fold 9", "n_val": int(len(val)),
                 "epochs_log": recs, "train": info, "env": C.env_info(), "nebula": S["nb"]}, os.path.join(out, f"seed{seed}.json"))


# ------------------------------------------------------------------------------------------------ step F
def april_sets(S, a):
    """the three April token sets [3, n, 512] (in memory); set 0 is checked to be the stored April tokens."""
    from baseline import groupsplit as G, twolevel_attack as TA
    store, y_all = S["store"], S["y_all"]
    nte = a.limit or D.NTE
    pool = np.array([int(r) for r in S["val_gs"] if y_all[r] == 0 and store.n_calls(int(r)) > 0], dtype=np.int64)
    assert len(pool) == 3161, len(pool)
    pool_n = np.array([store.n_calls(int(r)) for r in pool], dtype=np.int64)
    out = []
    for spec in SETS:
        tok, _ = TA.build_set(store, D.NTR, nte, pool, pool_n, None, spec, 512)
        out.append(tok)
        print(f"  set {spec[0]} built", flush=True)
    d = np.abs(out[0].astype(np.int64) - S["x_test"][:nte].astype(np.int64)).max()
    assert d == 0, f"unedited April tokens differ from x_test (max diff {d})"
    return out


def run_f(S, a, kind, seed, dev, choice, sets):
    import torch
    from baseline import common as C
    out = os.path.join(a.out, "F", kind)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, f"seed{seed}.json")):
        print(f"[F {kind} seed {seed}] already done", flush=True)
        return
    c = choice[kind]
    rows = np.arange(D.NTR)
    if a.limit:
        rows = np.sort(np.random.default_rng(0).permutation(rows)[:a.limit])
    else:
        assert int((S["ym_tr"][rows] == 0).sum()) == D.JAN_COUNTS[0]
    print(f"[F {kind} seed {seed}] {c['weights']} weights, {c['epoch']} epochs, training reports {len(rows):,}", flush=True)
    model, info = train_epochs(S, kind, c["weights"], seed, rows, dev, int(c["epoch"]))
    z = np.stack([predict(model, t, dev) for t in sets]).astype(np.float32)
    np.savez_compressed(os.path.join(out, f"seed{seed}.npz"), z=z, names=np.array([s[0] for s in SETS]))
    torch.save(model.state_dict(), os.path.join(out, f"seed{seed}.pt"))
    C.dump_json({"step": "F", "model": kind, "seed": seed, "lr": LR[kind], "choice": c, "train": info, "sets": [s[0] for s in SETS], "env": C.env_info(), "nebula": S["nb"]},
                os.path.join(out, f"seed{seed}.json"))


# ------------------------------------------------------------------------------------------------ driver
def jobs_for(a):
    if a.step == "S":
        seeds = a.seeds if a.seeds is not None else [0, 1, 2, 3, 4]
        return [(f"{m}:{w}:{s}", COST[m] * S_EPOCHS) for s in seeds for m in ("m3", "m1") for w in WEIGHTS]
    ch = json.load(open(a.choice))
    seeds = a.seeds if a.seeds is not None else list(range(10))
    return [(f"{m}:{s}", COST[m] * int(ch[m]["epoch"]) * 1.12 + 0.5) for s in seeds for m in ("m3", "m1")]


def worker(a):
    S = D.setup(a)
    from baseline import common as C, groupsplit as G
    sd = C.find_dir_with("split.npz")
    S["trn_gs"], S["val_gs"] = G.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))
    if a.step == "S":
        S["x_test"] = None                                   # step S has no access to April tokens
        for j in a.jobs:
            m, w, s = j.split(":")
            run_s(S, a, m, w, int(s), a.device)
    else:
        choice = json.load(open(a.choice))
        sets = april_sets(S, a)
        for j in a.jobs:
            m, s = j.split(":")
            run_f(S, a, m, int(s), a.device, choice, sets)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, choices=["S", "F"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--choice", default=None, help="step F: choice.json of baseline/fam_select.py")
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--worker", type=int, default=None)
    ap.add_argument("--jobs", nargs="*", default=[])
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke test only (CPU)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.step == "F":
        if not a.choice or not os.path.exists(a.choice):
            from baseline import common as C
            a.choice = os.path.join(C.find_dir_with("choice.json") or ".", "choice.json") if not a.choice else a.choice
        assert os.path.exists(a.choice), "step F needs choice.json"
        a.choice = os.path.abspath(a.choice)
    if a.worker is not None:
        return worker(a)
    return plan(a)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    parts = D.split_jobs(jobs_for(a), n_gpu)
    t0 = time.time()
    procs = []
    for g, js in enumerate(parts):
        if not js:
            continue
        log = open(os.path.join(a.out, "logs", f"fam_{a.step}_gpu{g}.log"), "a")
        cmd = [sys.executable, "-m", "baseline.fam_train", "--step", a.step, "--out", a.out, "--device", a.device, "--worker", str(g), "--jobs"] + js
        cmd += (["--choice", a.choice] if a.choice else []) + (["--limit", str(a.limit)] if a.limit else []) + (["--tokens", a.tokens] if a.tokens else [])
        procs.append((g, subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), log))
        print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {len(js)} jobs: {' '.join(js)}", flush=True)
    failed = []
    while procs:
        for item in list(procs):
            g, p, log = item
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g} worker exited with {p.returncode}", flush=True)
                print("".join(open(log.name).readlines()[-8:])[-1500:], flush=True)
                if p.returncode:
                    failed.append(g)
                    for _, q, _ in procs:
                        if q.poll() is None:
                            q.terminate()
                procs.remove(item)
        time.sleep(5)
    print(f"all jobs finished in {(time.time() - t0) / 60:.1f} min; failed workers: {failed}", flush=True)
    if failed:
        raise SystemExit(f"workers failed: {failed}")


if __name__ == "__main__":
    main()
