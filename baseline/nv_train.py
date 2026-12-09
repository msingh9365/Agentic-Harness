"""
JOB H (results/novelty/NOTES.md): retrain Job G's 42 leave-one-family-out (LOFO) models, save their weights, and compute the "unfamiliar report" scores
on April for them and for the final M1 / M3 (seeds 0-2).   (OURS; training = baseline/dr_train.py unchanged)

    python -m baseline.nv_train --out out --shard 0 --nshards 2       # plan: this kernel's share of the jobs, one worker process per GPU
    python -m baseline.nv_train --out out --worker 0 --jobs lofo:m1:3:0 ref:m3:1 ...   # one worker (smoke tests with --limit, CPU)

h(x) = the input of model.classifier_head[-1] (Linear(64, 1), the layer that outputs the logit), eval mode, standard first-512-token row; L2-normalised.
R = embeddings of the model's own January training reports.  N1 = mean cosine distance to the 10 nearest in R; N2 = min over the two classes of the Mahalanobis distance
(class means, one shared covariance + 1e-6 I, float64); N0 = -|logit|.
Output  <out>/nv/<tag>.npz (April logits, n0, n1, n2 float32; normalised April embeddings float16) + <tag>.json;  <out>/weights/<tag>.pt for the LOFO models.
tag = <model>_f<f>_s<seed> (LOFO) or ref_<model>_s<seed> (final models).  No edited report and no token of one is saved.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import dr_train as D

K_NN = 10
EPS_COV = 1e-6
COST = {"lofo:m1": 1.9, "lofo:m3": 4.6, "ref": 0.8}       # GPU-minutes (Job G training measurements + embedding pass), for the split over GPUs and kernels


def embed(model, x, dev, bs=512):
    """(h [n, 64] float32 un-normalised, logits [n] float32) in eval mode; h = input of the last Linear (classifier_head[-1])."""
    import torch
    last = model.classifier_head[-1]
    assert isinstance(last, torch.nn.Linear) and last.out_features == 1 and last.in_features == 64, last
    cap = {}
    hk = last.register_forward_pre_hook(lambda mod, inp: cap.__setitem__("h", inp[0].detach()))
    model.eval()
    H, Z = [], []
    with torch.no_grad():
        for i in range(0, len(x), bs):
            z = model(torch.from_numpy(np.asarray(x[i:i + bs])).long().to(dev)).float()
            H.append(cap["h"].float().cpu())
            Z.append(z.cpu())
    hk.remove()
    return torch.cat(H).numpy(), torch.cat(Z).numpy().reshape(-1).astype(np.float32)


def normalise(h):
    import torch
    t = torch.nn.functional.normalize(torch.from_numpy(h).double(), dim=1, eps=1e-12)
    n = t.norm(dim=1).numpy()
    zero = n < 0.5
    assert np.all(np.abs(n[~zero] - 1) <= 1e-4), "normalisation failed"
    return t.float().numpy(), int(zero.sum())


def knn_dist(A, R, dev, k=K_NN, block=2048):
    """mean cosine distance of each row of A to its k nearest rows of R (both normalised); exact, float32 matmul in blocks."""
    import torch
    Rt = torch.from_numpy(R).to(dev).T.contiguous()
    out = []
    for i in range(0, len(A), block):
        s = torch.from_numpy(A[i:i + block]).to(dev) @ Rt
        top = s.topk(k, dim=1).values
        out.append((1.0 - top).mean(1).cpu())
    return torch.cat(out).numpy().astype(np.float32)


def mahalanobis(A, R, yR):
    """min over classes of the Mahalanobis distance to the class means, one shared (pooled, 1/|R|) covariance + EPS_COV I, float64."""
    R = R.astype(np.float64)
    A = A.astype(np.float64)
    mus, S = [], np.zeros((R.shape[1], R.shape[1]))
    for c in (0, 1):
        Xc = R[yR == c]
        assert len(Xc) > 0
        mu = Xc.mean(0)
        mus.append(mu)
        d = Xc - mu
        S += d.T @ d
    S = S / len(R) + EPS_COV * np.eye(R.shape[1])
    P = np.linalg.inv(S)
    ds = []
    for mu in mus:
        d = A - mu
        ds.append(np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", d, P, d), 0.0)))
    return np.minimum(ds[0], ds[1]).astype(np.float32), {"cond_S": float(np.linalg.cond(S)), "n_benign_R": int((yR == 0).sum()), "n_malware_R": int((yR == 1).sum())}


def novelty(S, a, model, train_rows, dev, tag, fam, extra):
    """embeddings of R (January training rows) and of April; N0, N1, N2; writes <out>/nv/<tag>.npz and .json"""
    from baseline import common as C
    from sklearn.metrics import roc_auc_score
    t0 = time.time()
    xt = S["x_test"] if not a.limit else S["x_test"][:300]
    z_pred = D.predict(model, xt, dev)
    hA, zA = embed(model, xt, dev)
    assert hA.shape == (len(xt), 64), hA.shape
    dz = float(np.abs(zA.astype(np.float64) - z_pred).max())
    assert dz == 0.0 or dz <= 1e-5, f"logits of the embedding pass differ from predict: {dz}"
    hR, _ = embed(model, S["x_all"][train_rows], dev)
    assert hR.shape == (len(train_rows), 64)
    yR = S["y_all"][train_rows]
    if fam:
        assert int((S["ym_tr"][train_rows] == fam).sum()) == 0, "a report of the held-out family is in R"
    A, zeroA = normalise(hA)
    R, zeroR = normalise(hR)
    n1 = knn_dist(A, R, dev)
    n2, minfo = mahalanobis(A, R, yR)
    n0 = (-np.abs(z_pred)).astype(np.float32)
    for v in (z_pred, n0, n1, n2):
        assert v.shape == (len(xt),) and np.isfinite(v).all()
    os.makedirs(os.path.join(a.out, "nv"), exist_ok=True)
    np.savez_compressed(os.path.join(a.out, "nv", f"{tag}.npz"), z=z_pred, n0=n0, n1=n1, n2=n2, emb=A.astype(np.float16))
    yy = S["y_te"][:len(xt)]
    auc = float(roc_auc_score(yy, z_pred)) if len(set(yy.tolist())) == 2 else float("nan")
    rec = dict(extra, tag=tag, family_removed=fam, n_R=int(len(train_rows)), family_reports_in_R=(int((S["ym_tr"][train_rows] == fam).sum()) if fam else None),
               benign_in_R=int((yR == 0).sum()), emb_dim=int(hA.shape[1]), zero_vectors_april=zeroA, zero_vectors_R=zeroR, embed_logit_max_diff=dz, k=K_NN, eps_cov=EPS_COV,
               mahalanobis=minfo, april_auc_logits=auc, novelty_seconds=round(time.time() - t0, 1), env=C.env_info(), nebula=S["nb"])
    C.dump_json(rec, os.path.join(a.out, "nv", f"{tag}.json"))
    print(f"[{tag}] April AUC {auc:.4f} | R {len(train_rows):,} | zero vectors April {zeroA} R {zeroR} | novelty {time.time() - t0:.0f}s", flush=True)


def run_lofo(S, a, kind, fam, seed, dev):
    import torch
    tag = f"{kind}_f{fam}_s{seed}"
    if os.path.exists(os.path.join(a.out, "nv", f"{tag}.json")):
        print(f"[{tag}] already done", flush=True)
        return
    ym = S["ym_tr"]
    keep = np.flatnonzero(ym != fam)
    if a.limit:
        keep = np.sort(np.random.default_rng(0).permutation(keep)[:a.limit])
    n_ben = int((S["y_all"][keep] == 0).sum())
    if not a.limit:
        assert int((ym[keep] == fam).sum()) == 0 and n_ben == D.JAN_COUNTS[0] and len(keep) == D.NTR - D.JAN_COUNTS[fam]
    print(f"[{tag}] ({D.FAMILIES[fam]}) training reports {len(keep):,} (benign {n_ben:,})", flush=True)
    model, info = D.train(S, kind, seed, keep, np.zeros(len(keep), dtype=np.int64), dev)          # exactly Job G's run_p1 training call
    os.makedirs(os.path.join(a.out, "weights"), exist_ok=True)
    torch.save(model.state_dict(), os.path.join(a.out, "weights", f"{tag}.pt"))
    extra = {"kind": "lofo", "model": kind, "family_name": D.FAMILIES[fam], "seed": seed, "epochs": D.EPOCHS[kind], "lr": D.LR[kind], "n_train": int(len(keep)),
             "benign_in_training": n_ben, "family_reports_in_training": int((ym[keep] == fam).sum()), "pool_reports": int(len(S["pool_rows"])), "train": info}
    novelty(S, a, model, keep, dev, tag, fam, extra)


def run_ref(S, a, kind, seed, dev):
    import torch
    tag = f"ref_{kind}_s{seed}"
    if os.path.exists(os.path.join(a.out, "nv", f"{tag}.json")):
        print(f"[{tag}] already done", flush=True)
        return
    state = torch.load(D.find_input(kind, f"seed{seed}.pt"), map_location="cpu", weights_only=True)
    model = D.build_model(S, kind, seed)
    model.load_state_dict(state)
    model = model.to(dev).eval()
    stored = np.load(D.find_input(kind, f"seed{seed}_april.npy")).astype(np.float64)
    rows = np.arange(D.NTR) if not a.limit else np.sort(np.random.default_rng(0).permutation(D.NTR)[:a.limit])
    nl = a.limit and 300 or D.NTE
    z = D.predict(model, S["x_test"][:nl], dev)
    d = float(np.abs(stored[:nl] - z).max())
    print(f"[{tag}] recomputed April logits vs stored: max |diff| {d:.2e}", flush=True)
    extra = {"kind": "ref", "model": kind, "seed": seed, "stored_logits_max_diff": d}
    novelty(S, a, model, rows, dev, tag, 0, extra)


def jobs_all():
    jobs = [(f"ref:{m}:{s}", COST["ref"]) for m in ("m1", "m3") for s in (0, 1, 2)]
    jobs += [(f"lofo:{m}:{f}:{s}", COST[f"lofo:{m}"]) for s in (0, 1, 2) for f in D.FAMILIES for m in ("m1", "m3")]
    return jobs


def worker(a):
    S = D.setup(a)
    for j in a.jobs:
        f = j.split(":")
        if f[0] == "lofo":
            run_lofo(S, a, f[1], int(f[2]), int(f[3]), a.device)
        else:
            run_ref(S, a, f[1], int(f[2]), a.device)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    mine = D.split_jobs(jobs_all(), a.nshards)[a.shard]
    cost = dict(jobs_all())
    parts = D.split_jobs([(j, cost[j]) for j in mine], n_gpu)
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    t0 = time.time()
    procs = []
    for g, js in enumerate(parts):
        if not js:
            continue
        log = open(os.path.join(a.out, "logs", f"nv_shard{a.shard}_gpu{g}.log"), "a")
        cmd = [sys.executable, "-m", "baseline.nv_train", "--out", a.out, "--device", a.device, "--worker", str(g), "--jobs"] + js + (["--limit", str(a.limit)] if a.limit else [])
        procs.append((g, subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), log))
        print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {len(js)} jobs ({sum(cost[j] for j in js):.0f} est. min): {' '.join(js)}", flush=True)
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
                procs.remove(item)
        time.sleep(5)
    print(f"all jobs finished in {(time.time() - t0) / 60:.1f} min; failed workers: {failed}", flush=True)
    if failed:
        raise SystemExit(f"workers failed: {failed}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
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
