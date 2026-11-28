"""
R1-IMPROVE (Job A, pre-registered in results/groupsplit/r1_improve/NOTES.md): variants of the windowed M3 (R1) on a January fold, validation only, NO April.   (OURS; builds on baseline/r1.py, which is imported and not changed)

    python -m baseline.r1i --fold 9 --units "b:5e-4" "c:5e-4,c:1e-3" "d:5e-4" "d:1e-3" --seeds 0 1 2 --epochs 3 --out out --tag r1i_f9      # --plan style: one process per GPU
    python -m baseline.r1i --fold 4 --run "c:5e-4,c:1e-3" --seed 0 --epochs 3 --out out --tag r1i_f4                                      # one unit, one seed

A configuration is `<variant>:<lr>`: b = max over windows (multiple-instance BCE, as R1; `b:1e-3` is the R1-b reference), c = b fine-tuned from an M3 trained on the fold's TRAINING part only (final M3 recipe, 3 epochs, lr 1e-3),
d = log-mean-exp over windows, tau = 1 (BCE on that logit). A unit = configurations that share one process (c at two lrs shares one M3 init). Fold 9 = results/groupsplit/split.npz, fold 4 = results/groupsplit/epoch_study/folds/fold4/.
Recipe, padding, windows and the validation robustness sets are those of baseline/r1.py (select mode). Per epoch: validation pAUC@1e-2 / AUC / TPR@1e-2 / BCE of the report logit, R20, R100, threshold, and the benign
false-alarm share for reports with > 8 windows (and <= 8). No April label, token array or logit is read.
"""
import argparse
import copy
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import r1 as R1
from baseline.r1 import CHUNK, MAXW, RECIPE, NTR

TAU = 1.0
M3_EPOCHS, M3_LR = 3, 1e-3
PAD_EPOCH_SHIFT = 3                                       # the fine-tuning epochs of c use the padding streams of epochs 4, 5, 6 (the M3 init used 1, 2, 3)


# ----------------------------------------------------------------------------- pooling over windows (tested in baseline/tests/test_r1i.py)
def report_lme(z, counts, tau=TAU):
    """numpy: tau * log( mean_j exp(z_j / tau) ) per report (segments of `counts` consecutive windows)"""
    z = np.asarray(z, dtype=np.float64)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    m = np.maximum.reduceat(z, starts)
    s = np.add.reduceat(np.exp((z - np.repeat(m, counts)) / tau), starts)
    return (m + tau * np.log(s) - tau * np.log(np.asarray(counts, dtype=np.float64))).astype(np.float32)


def pool_fn(variant):
    return R1.report_max if variant in ("b", "c") else report_lme


def lme_torch(z, seg, n_seg, counts_t, tau=TAU):
    """torch: the same quantity for the windows z of n_seg reports (seg = report index per window, counts_t = windows per report); differentiable"""
    import torch
    m = torch.full((n_seg,), -1e30, device=z.device, dtype=z.dtype).scatter_reduce(0, seg, z.detach(), reduce="amax", include_self=True)
    s = torch.zeros(n_seg, device=z.device, dtype=z.dtype).scatter_add(0, seg, torch.exp((z - m[seg]) / tau))
    return m + tau * torch.log(s) - tau * torch.log(counts_t.to(z.dtype))


def train_epoch_lme(model, opt, W, owner, counts, yt, seed, epoch, dev, state):
    """variant d: one epoch of BCE on the log-mean-exp report logit; same batching, clipping and out-of-memory handling as r1.train_epoch_b; returns the mean report-level BCE"""
    import torch
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    perm = np.random.default_rng([9300, seed, epoch]).permutation(len(counts))
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    losses = []
    for s in range(0, len(perm), RECIPE["batch"]):
        batch = perm[s:s + RECIPE["batch"]]
        while True:
            try:
                opt.zero_grad(set_to_none=True)
                total = 0.0
                micro = state["micro"]
                for m0 in range(0, len(batch), micro):
                    mb = batch[m0:m0 + micro]
                    idx = np.concatenate([np.arange(starts[i], starts[i] + counts[i]) for i in mb])
                    seg = torch.from_numpy(np.repeat(np.arange(len(mb)), counts[mb])).to(dev)
                    x = torch.from_numpy(W[idx].astype(np.int64)).to(dev)
                    y = torch.from_numpy(yt[mb].astype(np.float32)).to(dev)
                    z = model(x).reshape(-1)
                    zr = lme_torch(z, seg, len(mb), torch.from_numpy(counts[mb]).to(dev))
                    loss = torch.nn.functional.binary_cross_entropy_with_logits(zr, y, reduction="sum") / len(batch)
                    loss.backward()
                    total += float(loss.detach())
                torch.nn.utils.clip_grad_norm_(params, RECIPE["clip"])
                opt.step()
                break
            except torch.cuda.OutOfMemoryError:
                opt.zero_grad(set_to_none=True)
                torch.cuda.empty_cache()
                if state["micro"] <= 1:
                    raise
                state["micro"] = max(1, state["micro"] // 2)
                print(f"CUDA out of memory: micro-batch of reports halved to {state['micro']}", flush=True)
        losses.append(total)
    return float(np.mean(losses))


# ----------------------------------------------------------------------------- data
def find_fold(fold, root=None):
    """directory with split.npz + split_hash.json of the given fold (fold 9: nebula-groupsplit, fold 4: es-folds/fold4)"""
    from baseline import common as C
    root = root or C.INPUT_ROOT
    for dp, dn, fn in os.walk(root):
        if "split.npz" in fn and "split_hash.json" in fn:
            try:
                if int(json.load(open(os.path.join(dp, "split_hash.json"))).get("fold", -1)) == fold:
                    return dp
            except Exception:
                pass
        if dp[len(root):].count(os.sep) > 6:
            dn[:] = []
    raise FileNotFoundError(f"fold {fold} (split.npz + split_hash.json) not found under {root}")


def first_rows(Wv, counts):
    return np.concatenate([[0], np.cumsum(counts)[:-1]])


def setup(a, final=False):
    from baseline import callstore as CS, common as C, groupsplit, inmem_pad
    nb = C.setup_nebula(require_patched=True)
    tokens = a.tokens or C.find_dir_with("all.npz")
    y_all = np.load(os.path.join(tokens, "labels.npz"))["y_train"]
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    sp = a.store if os.path.exists(a.store) else os.path.join(tokens, os.path.basename(a.store))
    store = CS.CallStore.load(sp)
    ntr = len(y_all)
    assert ntr == NTR and len(store) == ntr + 17402
    sd = a.split_dir or find_fold(a.fold)
    trn, val = groupsplit.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))                  # asserts the stored hash of THIS fold
    exp = {9: (66580, 8718), 4: (67831, 7467)}[a.fold]
    assert (len(trn), len(val)) == exp, (len(trn), len(val))
    pool_rows = inmem_pad.pool_rows_of(store, y_all, trn)
    assert not (set(pool_rows.tolist()) & set(val.tolist())), "padding pool must be disjoint from the validation part"
    if a.fold == 9 and not a.limit:
        assert len(pool_rows) == 21507, len(pool_rows)
    pool_n = np.array([store.n_calls(int(r)) for r in pool_rows], dtype=np.int64)
    if final:                                                                           # Step 3: train on ALL January reports; the padding pool stays the fold-9 TRAINING benign reports (as the final M3 and R1)
        assert a.fold == 9 and len(trn) + len(val) == ntr
        trn = np.arange(ntr)
    if a.limit:                                                                         # smoke test only
        rg = np.random.default_rng(0)
        trn, val = np.sort(rg.permutation(trn)[:a.limit]), np.sort(rg.permutation(val)[:max(60, a.limit // 4)])
    Wv, cv_counts = R1.windows_of_rows(store, val)
    # automatic check: window 1 of every validation report equals the standard 512-token row of the token array (no April file is opened)
    xt = np.load(os.path.join(tokens, "variants", "bpe50k_fix", "x_train.npy"), mmap_mode="r")
    st = first_rows(Wv, cv_counts)
    chk = np.random.default_rng(1).choice(len(val), min(500, len(val)), replace=False)
    bad = [int(i) for i in chk if not np.array_equal(Wv[st[i]].astype(np.int64), np.asarray(xt[int(val[i])]).astype(np.int64))]
    if bad:
        open(os.path.join(a.out, "STOP.txt"), "w").write(f"first window != standard 512-token row for {len(bad)} of {len(chk)} validation reports (e.g. rows {bad[:5]})\n")
        raise SystemExit("STOP: windowing check failed")
    rob = {} if final else {k: R1.val_robust_windows(store, y_all, val, pool_rows, k) for k in (20, 100)}
    return dict(nb=nb, store=store, y_all=y_all, vocab=vocab, trn=trn, val=val, pool_rows=pool_rows, pool_n=pool_n, Wv=Wv, cv_counts=cv_counts, rob=rob, yt=y_all[trn], yv=y_all[val], split_dir=sd, window_check=int(len(chk)))


def val_record(model, S, dev, variant, thr_first=False):
    """validation metrics of the report logit (pooling of `variant`; thr_first: score = first window only, the plain M3)"""
    from baseline import common as C, gap, padtest
    yv, cvc = S["yv"], S["cv_counts"]
    z = R1.score_windows(model, S["Wv"], dev)
    pool = (lambda zz, cc: zz[np.concatenate([[0], np.cumsum(cc)[:-1]])]) if thr_first else pool_fn(variant)
    zv = pool(z, cvc)
    mv = C.binary_metrics(yv, zv, decision=0.0)
    thr = padtest.thresholds(zv, yv, 0.01)
    rec = {"val_loss": gap.bce_logits(yv, zv), "val": gap.compact(mv), "val_thr": float(thr)}
    for k, (Wr, cr) in S["rob"].items():
        rec[f"R{k}"] = float((pool(R1.score_windows(model, Wr, dev), cr) > thr).mean())
    ben = yv == 0
    fa = zv > thr
    for nm, m in (("gt8", cvc > 8), ("le8", cvc <= 8)):
        rec[f"fa_share_{nm}"] = float(fa[ben & m].mean()) if (ben & m).any() else None
        rec[f"n_benign_{nm}"] = int((ben & m).sum())
    return rec, zv


def log_line(tag, seed, name, ep, train_loss, rec, secs):
    return (f"[{tag} {name} seed {seed}] epoch {ep}: train loss {train_loss:.4f} | val pAUC@1e-2 {rec['val']['pauc@0.01']:.3f} AUC {rec['val']['auc']:.4f} TPR@1e-2 {rec['val']['tpr@0.01']:.3f} "
            f"BCE {rec['val_loss']:.4f} R20 {rec['R20']:.3f} R100 {rec['R100']:.3f} FA>8w {rec['fa_share_gt8']} (n={rec['n_benign_gt8']}) | {secs:.0f}s")


# ----------------------------------------------------------------------------- M3 init (final M3 recipe on the fold's training part)
def train_m3_init(S, a, seed, dev):
    """M3 on the training part of the fold: balanced padding (the streams of epochs 1-3), first 512-token window only, the authors' trainer, lr 1e-3, 3 epochs. Returns (state dict on cpu, per-epoch records)."""
    from baseline import common as C, cv, pe
    out_dir = os.path.join(a.out, a.tag, "m3init")
    os.makedirs(out_dir, exist_ok=True)
    pt = os.path.join(out_dir, f"seed{seed}.pt")
    js = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(pt) and os.path.exists(js):
        return torch_load(pt), json.load(open(js))["per_epoch"]
    C.set_seed(seed)
    model = pe.build_chunks(len(S["vocab"]), dropout=RECIPE["dropout"], pe_mode="paper", pool_mode="attn")
    trainer = cv.make_trainer(model, dev, "binary", RECIPE["batch"], M3_LR, RECIPE["wd"], clip_grad_norm=RECIPE["clip"])
    log = []
    for ep in range(1, M3_EPOCHS + 1):
        te = time.time()
        W, owner = R1.build_epoch(S["store"], S["trn"], seed, ep, S["pool_rows"], S["pool_n"])
        first = np.concatenate([[0], np.cumsum(np.bincount(owner, minlength=len(S["trn"])))[:-1]])
        trainer.fit(W[first].astype(np.int32), S["yt"], epochs=1)
        train_loss = float(np.mean([float(v) for v in trainer.train_losses]))
        del W, owner
        rec, zv = val_record(model, S, dev, "m3", thr_first=True)
        rec.update({"epoch": ep, "train_loss": train_loss, "seconds_epoch": round(time.time() - te, 1)})
        np.save(os.path.join(out_dir, f"seed{seed}_epoch{ep}_val_logits.npy"), zv.astype(np.float32))
        log.append(rec)
        print(log_line(a.tag, seed, "m3init(first window)", ep, train_loss, rec, rec["seconds_epoch"]), flush=True)
    import torch
    sd = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    torch.save(sd, pt)
    C.dump_json({"fold": a.fold, "seed": seed, "recipe": {"lr": M3_LR, "epochs": M3_EPOCHS, **RECIPE}, "score": "first 512-token window only", "per_epoch": log}, js)
    return sd, log


def torch_load(p):
    import torch
    return torch.load(p, map_location="cpu", weights_only=True)


# ----------------------------------------------------------------------------- one configuration
def run_cfg(S, a, cfg, seed, init_state, dev):
    import torch
    from baseline import common as C, pe
    variant, lr = cfg.split(":")[0], float(cfg.split(":")[1])
    name = f"{variant}_lr{cfg.split(':')[1]}"
    out_dir = os.path.join(a.out, a.tag, name)
    os.makedirs(out_dir, exist_ok=True)
    res_path = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(res_path) and not a.force:
        print(f"[{a.tag} {name} seed {seed}] already done", flush=True)
        return
    C.set_seed(seed)
    model = pe.build_chunks(len(S["vocab"]), dropout=RECIPE["dropout"], pe_mode="paper", pool_mode="attn")
    if variant == "c":
        model.load_state_dict(init_state)
    model.to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=RECIPE["wd"])
    state = {"micro": 24}
    shift = PAD_EPOCH_SHIFT if variant == "c" else 0
    log, t0 = [], time.time()
    for ep in range(1, a.epochs + 1):
        te = time.time()
        W, owner = R1.build_epoch(S["store"], S["trn"], seed, ep + shift, S["pool_rows"], S["pool_n"])
        counts = np.bincount(owner, minlength=len(S["trn"]))
        t_build = time.time() - te
        if variant == "d":
            train_loss = train_epoch_lme(model, opt, W, owner, counts, S["yt"], seed, ep + shift, dev, state)
        else:
            train_loss = R1.train_epoch_b(model, opt, W, owner, counts, S["yt"], seed, ep + shift, dev, state)
        n_win = int(len(W))
        del W, owner
        rec, zv = val_record(model, S, dev, variant)
        rec.update({"epoch": ep, "train_loss": train_loss, "train_windows": n_win, "seconds_build": round(t_build, 1), "seconds_epoch": round(time.time() - te, 1)})
        np.save(os.path.join(out_dir, f"seed{seed}_epoch{ep}_val_logits.npy"), zv.astype(np.float32))
        log.append(rec)
        print(log_line(a.tag, seed, name, ep, train_loss, rec, rec["seconds_epoch"]), flush=True)
    C.dump_json({"tag": a.tag, "fold": a.fold, "cfg": cfg, "variant": variant, "lr": lr, "tau": TAU if variant == "d" else None, "seed": seed, "epochs": a.epochs, "recipe": {**RECIPE, "lr": lr}, "n_train": int(len(S["trn"])), "n_val": int(len(S["val"])),
                 "tokenizer": "bpe50k_fix", "split_hash_asserted": True, "window_check_reports": S["window_check"], "pool_reports": int(len(S["pool_rows"])), "max_windows": MAXW, "pad_epoch_shift": shift,
                 "m3_init": "M3 on the training part of the fold only (same seed)" if variant == "c" else None, "per_epoch": log, "env": C.env_info(), "nebula": S["nb"], "train_seconds": round(time.time() - t0, 1),
                 "april": "no April number computed or stored"}, res_path)


def run_final(a, cfg, seed):
    """Step 3 (only after choice.json says improvement): variant d (or any cfg) on all 75,298 January reports; weights and the APRIL logits (pooled report logit) after the LAST epoch only, no April metric computed here"""
    import torch
    from baseline import common as C, pe
    variant, lr = cfg.split(":")[0], float(cfg.split(":")[1])
    assert variant in ("b", "d")
    ch = json.load(open(a.choice)) if a.choice else None
    if ch is not None:
        assert ch["improvement"] and ch["chosen"]["cfg"] == f"{variant}_lr{cfg.split(':')[1]}" and ch["chosen"]["epoch"] == a.epochs, "final mode runs only the cell chosen in choice.json"
    S = setup(a, final=True)
    out_dir = os.path.join(a.out, a.tag)
    os.makedirs(out_dir, exist_ok=True)
    res_path = os.path.join(out_dir, f"seed{seed}.json")
    if os.path.exists(res_path) and not a.force:
        print(f"[{a.tag} seed {seed}] already done", flush=True)
        return
    ntr = int(len(S["y_all"]))
    dev = a.device
    C.set_seed(seed)
    model = pe.build_chunks(len(S["vocab"]), dropout=RECIPE["dropout"], pe_mode="paper", pool_mode="attn").to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=RECIPE["wd"])
    state, log, t0 = {"micro": 24}, [], time.time()
    for ep in range(1, a.epochs + 1):
        te = time.time()
        W, owner = R1.build_epoch(S["store"], S["trn"], seed, ep, S["pool_rows"], S["pool_n"])
        counts = np.bincount(owner, minlength=len(S["trn"]))
        fn = train_epoch_lme if variant == "d" else R1.train_epoch_b
        train_loss = fn(model, opt, W, owner, counts, S["yt"], seed, ep, dev, state)
        n_win = int(len(W))
        del W, owner
        log.append({"epoch": ep, "train_loss": train_loss, "train_windows": n_win, "seconds_epoch": round(time.time() - te, 1)})
        print(f"[{a.tag} seed {seed}] epoch {ep}: windows {n_win:,} train loss {train_loss:.4f} | {log[-1]['seconds_epoch']:.0f}s", flush=True)
    rows = np.arange(ntr, ntr + (200 if a.limit else 17402))
    Wt, ct = R1.windows_of_rows(S["store"], rows)
    zt = pool_fn(variant)(R1.score_windows(model, Wt, dev), ct)
    np.save(os.path.join(out_dir, f"seed{seed}_epoch{a.epochs}_test_logits.npy"), zt.astype(np.float32))
    torch.save({k_: v_.detach().cpu() for k_, v_ in model.state_dict().items()}, os.path.join(out_dir, f"seed{seed}_epoch{a.epochs}_model.pt"))
    C.dump_json({"tag": a.tag, "mode": "final", "variant": variant, "cfg": cfg, "lr": lr, "tau": TAU if variant == "d" else None, "seed": seed, "epochs": a.epochs, "recipe": {**RECIPE, "lr": lr}, "n_train": int(len(S["trn"])),
                 "tokenizer": "bpe50k_fix", "split_hash_asserted": True, "pool_reports": int(len(S["pool_rows"])), "max_windows": MAXW, "per_epoch": log, "env": C.env_info(), "nebula": S["nb"], "train_seconds": round(time.time() - t0, 1),
                 "april": "logits after the last epoch stored (final mode); not evaluated here"}, res_path)


def run_unit(a, unit, seed):
    S = setup(a)
    dev = a.device
    cfgs = unit.split(",")
    init = None
    if any(c.startswith("c:") for c in cfgs):
        init, _ = train_m3_init(S, a, seed, dev)
    for cfg in cfgs:
        run_cfg(S, a, cfg, seed, init, dev)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [(u, s) for u in a.units for s in a.seeds]
    running, failed, t0 = {}, [], time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                u, s = jobs.pop(0)
                lname = f"{a.tag}_{u.replace(':', '').replace(',', '_')}_seed{s}"
                log = open(os.path.join(a.out, "logs", lname + ".log"), "a")
                cmd = [sys.executable, "-m", "baseline.r1i", "--fold", str(a.fold), "--run", u, "--seed", str(s), "--epochs", str(a.epochs), "--out", a.out, "--tag", a.tag, "--device", a.device, "--store", a.store] + (["--limit", str(a.limit)] if a.limit else []) + (["--final", "--choice", a.choice] if a.final else [])
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), lname, log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {lname}", flush=True)
        for g, (p, name, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {name} exited with {p.returncode}", flush=True)
                lines = [l for l in open(os.path.join(a.out, "logs", name + ".log")).readlines() if "epoch" in l or "Error" in l or "STOP" in l]
                print("".join(lines[-4:])[-1200:], flush=True)
                if p.returncode:
                    failed.append(name)
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"runs failed: {failed}")
                del running[g]
        time.sleep(5)
    print(f"all runs finished in {(time.time() - t0) / 60:.1f} min; failed: {failed}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fold", type=int, required=True, choices=[9, 4])
    ap.add_argument("--units", nargs="*", default=None, help="plan mode: units like 'b:5e-4' or 'c:5e-4,c:1e-3'")
    ap.add_argument("--run", default=None, help="run one unit (a comma-separated list of configurations sharing one process)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--store", default="all.npz")
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke test only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--final", action="store_true", help="Step 3: train the chosen cell on all January reports (needs --choice results/groupsplit/r1_improve/choice.json), store the April logits after the last epoch")
    ap.add_argument("--choice", default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.run and a.final:
        return run_final(a, a.run, a.seed)
    if a.run:
        return run_unit(a, a.run, a.seed)
    assert a.units, "give --units (plan) or --run"
    return plan(a)


if __name__ == "__main__":
    main()
