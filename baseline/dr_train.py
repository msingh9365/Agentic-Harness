"""
JOB G (results/drift/NOTES.md): leave-one-family-out training (Part 1) and small-labelling-budget fine-tuning (Part 2) of the final M1 and M3.   (OURS; the training code path is that of baseline/v2pe.py)

    python -m baseline.dr_train --part 1 --out out [--seeds 0 1 2]            # D1 (no family removed, seed 0) + 42 LOFO runs; one worker process per GPU
    python -m baseline.dr_train --part 2 --out out [--seeds 0 1 2 3 4]        # 100 fine-tunes (10 per model and seed)
    python -m baseline.dr_train --part 1 --worker 0 --jobs m1:3:0 m3:5:1 ...  # one worker (used by the plan; also for smoke tests with --limit)

M1 = flatten head, lr 2e-3, 1 epoch, one fit.  M3 = attention pooling, balanced padding (p 0.5, k ~ U{1..50}, prepend / insert 50/50, stream 7000, pool = the 21,507 benign reports of the group-split
training part), lr 1e-3, 3 epochs, one fit per epoch.  AdamW wd 1e-2, batch 96, clip 0.5, dropout 0.3 (RECIPE of baseline/v2pe.py).  Family codes: 0 benign, 1 backdoor, 2 coinminer, 3 dropper, 4 keylogger, 5 ransomware, 6 rat, 7 trojan.
Part 1 output  <out>/p1/<model>_f<code>/seed<k>_april.npy (April logits of ALL 17,402 reports after the last epoch, logits only) + seed<k>.json; code 0 = D1 (nothing removed).
Part 2 output  <out>/p2/<model>/seed<k>.npz (TEST-row logits of every fine-tune, the chosen row numbers, the threshold t, the base logits) + seed<k>.json.
No edited report and no token of one is ever saved.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np

NTR, NTE = 75298, 17402
FAMILIES = {1: "backdoor", 2: "coinminer", 3: "dropper", 4: "keylogger", 5: "ransomware", 6: "rat", 7: "trojan"}
JAN_COUNTS = [24668, 11061, 6891, 8243, 4378, 9627, 1697, 8733]
APR_COUNTS = [8003, 1940, 1684, 252, 1041, 2139, 1258, 1085]
LR = {"m1": 2e-3, "m3": 1e-3}
EPOCHS = {"m1": 1, "m3": 3}
FT_LR = {"m1": 2e-4, "m3": 1e-4}                     # 1/10 of the original lr
KS = (50, 200, 500)
STRATS = ("random", "uncertain", "diverse")
STREAM = 7000
SPLIT_SHA = "c9808ac80617af62a62a233e284fce955c3993acb89f62ccecfcfbb19f9d3bd3"
HERE = os.path.dirname(os.path.abspath(__file__))
COST = {"m1": 1.3, "m3": 4.0}                        # GPU-minutes of a full run (Stage I measurements), for the static split over the GPUs


# ------------------------------------------------------------------------------------------------ data
def setup(a):
    from baseline import callstore as CS, common as C, gap, groupsplit, inmem_pad
    nb = C.setup_nebula(require_patched=True)
    tokens = a.tokens or C.find_dir_with("all.npz")
    lab = np.load(os.path.join(tokens, "labels.npz"))
    ym_tr, ym_te = lab["ym_train"].astype(int), lab["ym_test"].astype(int)
    y_all, y_te = lab["y_train"].astype(int), lab["y_test"].astype(int)
    assert len(ym_tr) == NTR and len(ym_te) == NTE
    assert np.bincount(ym_tr, minlength=8).tolist() == JAN_COUNTS and np.bincount(ym_te, minlength=8).tolist() == APR_COUNTS, "family coding differs from NOTES section 1"
    assert np.array_equal(y_all, (ym_tr > 0).astype(int)) and np.array_equal(y_te, (ym_te > 0).astype(int))
    x_all, x_test, vocab = gap.load(tokens, "bpe50k_fix")
    assert len(x_all) == NTR and len(x_test) == NTE
    store = CS.CallStore.load(os.path.join(tokens, "all.npz"))
    assert len(store) == NTR + NTE
    sd = C.find_dir_with("split.npz")
    trn_gs, val_gs = groupsplit.val_slice(os.path.join(sd, "split.npz"), os.path.join(sd, "split_hash.json"))
    pool_rows = inmem_pad.pool_rows_of(store, y_all, trn_gs)
    assert not (set(pool_rows.tolist()) & set(val_gs.tolist()))
    if not a.limit:
        assert len(pool_rows) == 21507, len(pool_rows)
    pool_n = np.array([store.n_calls(int(r)) for r in pool_rows], dtype=np.int64)
    S = dict(nb=nb, store=store, x_all=x_all, x_test=x_test, vocab=vocab, ym_tr=ym_tr, ym_te=ym_te, y_all=y_all, y_te=y_te, pool_rows=pool_rows, pool_n=pool_n, tokens=tokens,
             y_comb=np.concatenate([y_all, y_te]))
    return S


def find_input(model, name):
    """<INPUT>/.../gs-fix-models/<model>/<name> (the Stage I weights and stored April logits of M1 and M3)"""
    from baseline import common as C
    for dp, dn, fn in os.walk(C.INPUT_ROOT):
        if os.path.basename(dp) == model and name in fn:
            return os.path.join(dp, name)
    raise FileNotFoundError(f"{model}/{name} not found under {C.INPUT_ROOT}")


def build_model(S, kind, seed):
    from baseline import common as C, pe
    C.set_seed(seed)
    return pe.build_chunks(len(S["vocab"]), dropout=0.3, pe_mode="paper", pool_mode="flatten" if kind == "m1" else "attn")


def make_trainer(model, dev, lr):
    from baseline import cv
    return cv.make_trainer(model, dev, "binary", 96, lr, 1e-2, clip_grad_norm=0.5)


def edit_rows(S, kind, seed, epoch, rows, copies, X):
    """overlay the balanced-padding edits of (seed, epoch) on the token matrix X (one row per training entry; rows = store row numbers, copies = 0 for the first copy of a report).
    Plan key = row + 1,000,000 * copy, so copy 0 receives exactly the plan of baseline.inmem_pad.epoch_edits (stream 7000). In memory only."""
    from baseline import inmem_pad
    from baseline.make_pad import plan_train_row
    n_ed = 0
    for p, (r, c) in enumerate(zip(rows, copies)):
        r = int(r)
        plan = plan_train_row(r + 1_000_000 * int(c), seed, epoch, S["store"].n_calls(r), S["pool_n"], STREAM, 0.5)
        if plan is None:
            continue
        X[p] = inmem_pad.edit_row(S["store"], r, plan, S["pool_rows"])[0].astype(X.dtype)
        n_ed += 1
    return n_ed


def tokens_of(S, rows):
    rows = np.asarray(rows, dtype=np.int64)
    X = np.empty((len(rows), S["x_all"].shape[1]), dtype=S["x_all"].dtype)
    jan = rows < NTR
    X[jan] = S["x_all"][rows[jan]]
    X[~jan] = S["x_test"][rows[~jan] - NTR]
    return X


def train(S, kind, seed, rows, copies, dev, state=None, lr=None, epochs=None):
    """train (state None: from scratch, final recipe) or fine-tune (state = base weights) on the entries `rows` (store row numbers; repeats allowed); returns (model, info)"""
    import torch
    from baseline import common as C
    model = build_model(S, kind, seed)
    if state is not None:
        model.load_state_dict(state)
    model = model.to(dev)
    lr = lr or LR[kind]
    epochs = epochs or EPOCHS[kind]
    trainer = make_trainer(model, dev, lr)
    yt = S["y_comb"][rows]
    X0 = tokens_of(S, rows)
    info = {"n_train": int(len(rows)), "edited": []}
    if state is not None:
        C.set_seed(seed)
    t0 = time.time()
    for ep in range(1, epochs + 1):
        if kind == "m3":
            X = X0.copy()
            info["edited"].append(edit_rows(S, kind, seed, ep, rows, copies, X))
        else:
            X = X0
        trainer.fit(X, yt, epochs=1)
        print(f"    epoch {ep}/{epochs} done ({time.time() - t0:.0f}s)", flush=True)
    info["seconds"] = round(time.time() - t0, 1)
    return model, info


def predict(model, x, dev):
    from baseline import cv
    return cv.predict_logits(model, x, dev, bs=512).astype(np.float32)


# ------------------------------------------------------------------------------------------------ Part 1
def run_p1(S, a, kind, fam, seed, dev):
    from baseline import common as C
    from sklearn.metrics import roc_auc_score
    out = os.path.join(a.out, "p1", f"{kind}_f{fam}")
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, f"seed{seed}.json")):
        print(f"[{kind} f{fam} seed {seed}] already done", flush=True)
        return
    ym = S["ym_tr"]
    keep = np.flatnonzero(ym != fam) if fam else np.arange(NTR)
    if a.limit:
        rg = np.random.default_rng(0)
        keep = np.sort(rg.permutation(keep)[:a.limit])
    n_ben = int((S["y_all"][keep] == 0).sum())
    if not a.limit:
        assert fam == 0 or int((ym[keep] == fam).sum()) == 0, "a report of the held-out family is in the training set"
        assert n_ben == JAN_COUNTS[0], n_ben
        assert len(keep) == NTR - (JAN_COUNTS[fam] if fam else 0), len(keep)
    print(f"[{kind} f{fam} ({FAMILIES.get(fam, 'none removed')}) seed {seed}] training reports {len(keep):,} (benign {n_ben:,}; held-out family reports in training: {int((ym[keep] == fam).sum()) if fam else 0})", flush=True)
    model, info = train(S, kind, seed, keep, np.zeros(len(keep), dtype=np.int64), dev)
    xt = S["x_test"] if not a.limit else S["x_test"][:300]
    z = predict(model, xt, dev)
    np.save(os.path.join(out, f"seed{seed}_april.npy"), z)
    rec = {"model": kind, "family_removed": fam, "family_name": FAMILIES.get(fam, "none (D1)"), "seed": seed, "epochs": EPOCHS[kind], "lr": LR[kind], "n_train": int(len(keep)), "benign_in_training": n_ben,
           "family_reports_in_training": int((ym[keep] == fam).sum()) if fam else None, "pool_reports": int(len(S["pool_rows"])), "tokenizer": "bpe50k_fix", "train": info, "env": C.env_info(), "nebula": S["nb"]}
    ylim = S["y_te"][:len(z)]
    if len(set(ylim.tolist())) == 2:
        rec["april_auc_all"] = float(roc_auc_score(ylim, z))                   # a guard value only; evaluated by dr_eval1
    if fam == 0 and not a.limit:                                                 # D1: reproduction of the stored final logits
        ref = np.load(find_input(kind, f"seed{seed}_april.npy")).astype(np.float64)
        d = float(np.abs(ref - z.astype(np.float64)).max())
        rec["d1_max_abs_diff_to_stored"] = d
        rec["d1_ok"] = bool(d <= 2e-3)
        print(f"[{kind} D1 seed {seed}] max |logit - stored final logit| = {d:.2e} ({'ok' if d <= 2e-3 else 'FAILED'})", flush=True)
    C.dump_json(rec, os.path.join(out, f"seed{seed}.json"))


# ------------------------------------------------------------------------------------------------ Part 2
def load_b1():
    p = os.path.join(HERE, "b1_split_data.npz")
    assert hashlib.sha256(open(p, "rb").read()).hexdigest() == SPLIT_SHA, "B1 split file differs from the committed one"
    sp = np.load(p)
    gr = np.load(os.path.join(HERE, "dr_groups.npz"))["groups"]
    assert len(gr) == NTE
    return sp["adapt"].astype(np.int64), sp["test"].astype(np.int64), sp["test_unseen"].astype(bool), gr.astype(np.int64)


def choose(strategy, k, seed, z_adapt, adapt, groups, t):
    """k ADAPT row numbers (April row numbers) by `strategy`; uses the base model's ADAPT logits only (no label)."""
    if strategy == "random":
        return np.sort(np.random.default_rng([9500, seed, k]).choice(np.sort(adapt), k, replace=False))
    order = np.argsort(np.abs(z_adapt.astype(np.float64) - t), kind="stable")           # ties by position = row order (adapt is sorted)
    if strategy == "uncertain":
        return np.sort(adapt[order[:k]])
    used, pick = set(), []
    for i in order:
        g = int(groups[adapt[i]])
        if g in used:
            continue
        used.add(g)
        pick.append(int(adapt[i]))
        if len(pick) == k:
            break
    assert len(pick) == k
    return np.sort(np.array(pick, dtype=np.int64))


def run_p2(S, a, kind, seed, dev):
    import torch
    from baseline import common as C, padtest
    from sklearn.metrics import roc_auc_score
    out = os.path.join(a.out, "p2", kind)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, f"seed{seed}.json")):
        print(f"[p2 {kind} seed {seed}] already done", flush=True)
        return
    adapt, test, unseen, groups = load_b1()
    assert not (set(adapt.tolist()) & set(test.tolist())) and len(adapt) == 8960 and len(test) == 8442
    assert not (set(groups[adapt].tolist()) & set(groups[test].tolist())), "a group is in both halves"
    state = torch.load(find_input(kind, f"seed{seed}.pt"), map_location="cpu", weights_only=True)
    base = build_model(S, kind, seed)
    base.load_state_dict(state)
    base = base.to(dev).eval()
    t0 = time.time()
    stored = np.load(find_input(kind, f"seed{seed}_april.npy")).astype(np.float64)
    nl = a.limit or NTE
    z_apr = predict(base, S["x_test"][:nl], dev)                                      # base model on April rows: only the consistency check against the stored logits
    d = float(np.abs(stored[:nl] - z_apr.astype(np.float64)).max())
    print(f"[p2 {kind} seed {seed}] base logits recomputed vs stored: max |diff| {d:.2e} ({'ok' if d <= 2e-3 else 'FAILED'})", flush=True)
    assert d <= 2e-3 or a.limit, "base logits differ from the stored final logits"
    z_adapt = stored[adapt].astype(np.float32)                                        # the stored logits are the ones used for the choice
    ben = np.flatnonzero(S["y_all"] == 0)[:(a.limit or NTR)]
    z_jan = predict(base, S["x_all"][ben], dev)
    t = float(padtest.thresholds(z_jan, np.zeros(len(z_jan), dtype=int), 0.01))
    print(f"[p2 {kind} seed {seed}] threshold t (1% FPR on {len(ben):,} January benign) = {t:.4f}", flush=True)
    n_jan = a.limit or int(round(0.2 * NTR))
    jan20 = np.sort(np.random.default_rng([9600, seed]).choice(NTR, n_jan, replace=False))
    sha = hashlib.sha256(jan20.astype(np.int64).tobytes()).hexdigest()
    del base
    res = {"t": t, "jan20_sha256": sha, "base_logits_test": stored[test].astype(np.float32), "unseen": unseen}
    rec = {"model": kind, "seed": seed, "t": t, "jan20_sha256": sha, "n_jan20": int(len(jan20)), "base_recompute_max_diff": d, "runs": {}}
    configs = [("control", 0)] + [(s, k) for k in KS for s in STRATS]
    xt_test = S["x_test"][test][:(200 if a.limit else None)]
    for strat, k in configs:
        t1 = time.time()
        if k == 0:
            sel = np.zeros(0, dtype=np.int64)
            rows, copies = jan20, np.zeros(len(jan20), dtype=np.int64)
        else:
            sel = choose(strat, k, seed, z_adapt, adapt, groups, t)
            assert set(sel.tolist()) <= set(adapt.tolist()) and not (set(sel.tolist()) & set(test.tolist())), "a chosen report is not an ADAPT report"
            r_rep = -(-1500 // k)
            rows = np.concatenate([jan20, np.tile(NTR + sel, r_rep)])
            copies = np.concatenate([np.zeros(len(jan20), dtype=np.int64), np.repeat(np.arange(r_rep), k)])
            assert len(rows) == len(jan20) + r_rep * k
        assert not (set((rows[rows >= NTR] - NTR).tolist()) & set(test.tolist())), "a TEST report entered a training set"
        model, info = train(S, kind, seed, rows, copies, dev, state=state, lr=FT_LR[kind], epochs=1)
        zt = predict(model, xt_test, dev)
        name = f"{strat}_{k}"
        res[f"z_{name}"] = zt
        res[f"sel_{name}"] = sel
        yy = S["y_te"][test][:len(zt)]
        auc = float(roc_auc_score(yy, zt)) if len(set(yy.tolist())) == 2 else float("nan")
        rec["runs"][name] = {"k": k, "strategy": strat, "n_train": info["n_train"], "repeats": (-(-1500 // k) if k else 0), "test_auc": auc, "seconds": round(time.time() - t1, 1),
                             "chosen_malware": (int(S["y_te"][sel].sum()) if k else None), "chosen_groups": (int(len(set(groups[sel].tolist()))) if k else None), "edited_epoch1": info["edited"][:1] if info["edited"] else None}
        print(f"[p2 {kind} seed {seed}] {name}: TEST AUC {auc:.4f} | {time.time() - t1:.0f}s", flush=True)
        del model
    np.savez_compressed(os.path.join(out, f"seed{seed}.npz"), **res)
    rec["seconds"] = round(time.time() - t0, 1)
    rec["env"], rec["nebula"] = C.env_info(), S["nb"]
    C.dump_json(rec, os.path.join(out, f"seed{seed}.json"))


# ------------------------------------------------------------------------------------------------ driver
def jobs_for(a):
    if a.part == 1:
        seeds = a.seeds or [0, 1, 2]
        jobs = [(f"{m}:0:0", COST[m]) for m in ("m1", "m3")] if 0 in seeds else []                 # D1 first
        jobs += [(f"{m}:{f}:{s}", COST[m]) for s in seeds for f in FAMILIES for m in ("m1", "m3")]
    else:
        seeds = a.seeds or [0, 1, 2, 3, 4]
        jobs = [(f"{m}:{s}", COST[m] * 0.6 + 1.0) for s in seeds for m in ("m3", "m1")]
    return jobs


def split_jobs(jobs, n):
    """static longest-processing-time split of the jobs over n workers (order inside a worker kept as in `jobs`)"""
    load, part = [0.0] * n, [[] for _ in range(n)]
    for j, c in sorted(jobs, key=lambda x: -x[1]):
        g = int(np.argmin(load))
        part[g].append(j)
        load[g] += c
    order = {j: i for i, (j, _) in enumerate(jobs)}
    return [sorted(p, key=lambda j: order[j]) for p in part]


def worker(a):
    S = setup(a)
    dev = a.device
    for j in a.jobs:
        f = j.split(":")
        if a.part == 1:
            run_p1(S, a, f[0], int(f[1]), int(f[2]), dev)
        else:
            run_p2(S, a, f[0], int(f[1]), dev)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    parts = split_jobs(jobs_for(a), n_gpu)
    t0 = time.time()
    procs = []
    for g, js in enumerate(parts):
        if not js:
            continue
        log = open(os.path.join(a.out, "logs", f"dr_p{a.part}_gpu{g}.log"), "a")
        cmd = [sys.executable, "-m", "baseline.dr_train", "--part", str(a.part), "--out", a.out, "--device", a.device, "--worker", str(g), "--jobs"] + js + (["--limit", str(a.limit)] if a.limit else [])
        procs.append((g, subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), log))
        print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {len(js)} jobs: {' '.join(js)}", flush=True)
    failed = []
    while procs:
        for item in list(procs):
            g, p, log = item
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g} worker exited with {p.returncode}", flush=True)
                print("".join(open(log.name).readlines()[-6:])[-1200:], flush=True)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, required=True, choices=[1, 2])
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--worker", type=int, default=None)
    ap.add_argument("--jobs", nargs="*", default=[])
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke test only (CPU)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.worker is not None:
        return worker(a)
    return plan(a)


if __name__ == "__main__":
    main()
