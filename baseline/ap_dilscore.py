"""
JOB F (results/append_padding/NOTES.md section 5): scores of the 15 edit sets of baseline/dilution.py (Job E) for one family of this job (m3a, r1da, r1dao, or r1d / m3 for sets never scored), 10 seeds, all 17,402 April reports. Scores only.   (OURS; baseline/dil_score.py with strides)

    python -m baseline.ap_dilscore --family r1dao --search <dir with r1dao/seed<k>.pt, seed<k>_april.npy> --out out [--seeds 0 ... 9] [--plan]

Windows as baseline/ap_fam.py (stride 512 or 256, cap 32,768 tokens; m3a: the first window). Identical windows inside one chunk of reports are scored once. Checks (STOP.txt): unedited scores = stored April logits (1e-4);
the number of windows of every edited report = the formula; no seed with unedited April AUC < 0.6; the edited token total = the original total + the added tokens (set builder `dilution.build_all`, checked by dil_sets.py).
Output: scores_<family>[_part<g>].npz: names, tot, nwin, seed<k> [sets, n].
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import ap_fam

TOL = 1e-4


def stop(out, msg):
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "STOP.txt"), "a").write(msg + "\n")
    raise SystemExit("STOP: " + msg)


def run(a):
    from baseline import common as C, dilution as D, dil_inputs, gs_attack as GA
    from baseline.r1 import score_windows
    C.setup_nebula(require_patched=True)
    store, y_test, ntr, pool, pool_n = dil_inputs.load_inputs(a.store, a.tokens, a.ranking, a.split_dir)
    tokens = a.tokens or C.find_dir_with("all.npz")
    fam, seeds = a.family, a.seeds
    specs = D.set_list()
    S, n = len(specs), (a.limit_test or len(y_test))
    models = {s: ap_fam.load_model(fam, s, a.search, a.device, ap_fam.vocab_size(tokens)) for s in seeds}
    res = {s: np.zeros((S, n), dtype=np.float32) for s in seeds}
    tot = np.zeros((S, n), dtype=np.int64)
    nwin = np.zeros((S, n), dtype=np.int32)
    n_unique = n_all = 0
    t0 = time.time()
    for c0 in range(0, n, a.chunk):
        c1 = min(c0 + a.chunk, n)
        built = [D.build_all(store, ntr, t, specs, pool, pool_n) for t in range(c0, c1)]
        keys, uniq, idx_list, counts = {}, [], [], []
        for j, sp in enumerate(specs):
            for i in range(c1 - c0):
                tok, total, na = built[i][sp["name"]]
                tot[j, c0 + i] = total
                w = ap_fam.windows(fam, tok[:min(total, len(tok))], total)
                if len(w) != ap_fam.n_windows(fam, total):
                    stop(a.out, f"{fam} set {sp['name']} report {c0 + i}: {len(w)} windows, expected {ap_fam.n_windows(fam, total)}")
                ids = np.empty(len(w), dtype=np.int64)
                for k in range(len(w)):
                    b = w[k].tobytes()
                    u = keys.get(b)
                    if u is None:
                        u = keys[b] = len(uniq)
                        uniq.append(w[k])
                    ids[k] = u
                idx_list.append(ids)
                counts.append(len(w))
                nwin[j, c0 + i] = len(w)
        Wu = np.stack(uniq)
        allidx, counts = np.concatenate(idx_list), np.asarray(counts)
        n_unique += len(Wu)
        n_all += int(counts.sum())
        for s in seeds:
            z = score_windows(models[s], Wu, a.device, bs=2048)[allidx]
            res[s][:, c0:c1] = ap_fam.pool(fam, z, counts).reshape(S, c1 - c0)
        print(f"[{fam}] reports {c1}/{n}: windows {n_all:,}, scored {n_unique:,} ({time.time() - t0:.0f}s)", flush=True)
    chk = {"family": fam, "seeds": seeds, "n_reports": n, "scored_distinct": int(n_unique), "scored_total_before_sharing": int(n_all), "tolerance": TOL, "unedited_vs_stored_april_logits_max_abs_diff": {}, "unedited_auc": {}}
    from sklearn.metrics import roc_auc_score
    for s in seeds:
        ref = np.load(GA.find_file(fam, f"seed{s}_april.npy", a.search)).astype(np.float64).reshape(-1)[:n]
        chk["unedited_vs_stored_april_logits_max_abs_diff"][f"seed{s}"] = float(np.abs(ref - res[s][0].astype(np.float64)).max())
        chk["unedited_auc"][f"seed{s}"] = float(roc_auc_score(y_test[:n], res[s][0])) if n == len(y_test) else None
    os.makedirs(a.out, exist_ok=True)
    part = f"_part{a.part}" if a.part is not None else ""
    json.dump(chk, open(os.path.join(a.out, f"checks_dilscore_{fam}{part}.json"), "w"), indent=1)
    worst = max(chk["unedited_vs_stored_april_logits_max_abs_diff"].values())
    if worst >= TOL:
        stop(a.out, f"{fam}: unedited scores differ from the stored April logits by {worst:.2e} (limit {TOL})")
    if n == len(y_test) and min(chk["unedited_auc"].values()) < 0.6:
        stop(a.out, f"{fam}: a seed has unedited April AUC below 0.6")
    np.savez_compressed(os.path.join(a.out, f"scores_{fam}{part}.npz"), names=np.array([sp["name"] for sp in specs]), tot=tot, nwin=nwin, **{f"seed{s}": res[s] for s in seeds})
    print("done", fam, json.dumps({"max_diff_unedited": worst, "distinct_scored": int(n_unique)}), flush=True)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    groups = [g for g in (a.seeds[i::n_gpu] for i in range(n_gpu)) if g]
    procs = []
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    for g, sd in enumerate(groups):
        log = open(os.path.join(a.out, "logs", f"dilscore_{a.family}_part{g}.log"), "a")
        cmd = [sys.executable, "-m", "baseline.ap_dilscore", "--family", a.family, "--search", a.search, "--out", a.out, "--device", a.device, "--chunk", str(a.chunk), "--part", str(g), "--seeds"] + [str(s) for s in sd] + \
              (["--limit-test", str(a.limit_test)] if a.limit_test else [])
        procs.append((subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), log))
    for p, log in procs:
        p.wait()
        log.close()
        print("exit", p.returncode, "".join(open(log.name).readlines()[-2:])[-400:], flush=True)
        if p.returncode:
            raise SystemExit("dilution scoring failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=list(ap_fam.FAMS))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--part", type=int, default=None)
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=list(range(10)))
    ap.add_argument("--store", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--ranking", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--chunk", type=int, default=128)
    ap.add_argument("--limit-test", type=int, default=0)
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
