"""
JOB E (results/dilution/NOTES.md sections 4 and 5): scores of the 15 edit sets of baseline/dilution.py for one model family, 10 seeds, all 17,402 April reports. Scores only; edited reports exist in memory only.   (OURS)

    python -m baseline.dil_score --family r1d --search <dir with r1d/seed<k>.pt and r1d/seed<k>_april.npy> --out out [--seeds 0 ... 9]
    python -m baseline.dil_score --plan --families r1d r1 m4 m3 --search ... --out out        # one process per GPU

Families: r1d (R1-improve (d): log-mean-exp over the windows), r1 (R1-b: maximum over the windows), m3 (first 512 tokens), m4 (two-level model, first 4,096 tokens).
For the windowed families every report is cut into windows of 512 tokens (stride 512, at most 64, the last zero padded). Windows that are byte-identical inside one chunk of reports (the nested random appends, the unchanged
original windows) are scored once. M3 and M4 score one array per report (identical first 512 / 4,096 tokens are scored once).
Checks (STOP.txt in the out folder): unedited scores = stored April logits (tolerance 1e-4); the number of windows of every edited report = min(64, ceil(total / 512)); no seed with unedited April AUC < 0.6.
Output: scores_<family>.npz: names, tot (uncapped token total per set and report), nwin (windows per set and report, windowed families), seed<k> [sets, n] report logits, and for r1d also seedmax<k> (the maximum window logit).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

AUC_MIN = 0.6
TOL = 1e-4


def stop(out, msg):
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "STOP.txt"), "a").write(msg + "\n")
    raise SystemExit("STOP: " + msg)


def run(a):
    import torch
    from baseline import common as C, dilution as D, dil_inputs, gs_attack as GA, pe
    from baseline.r1 import CHUNK, CUT, report_max, score_windows, windows_from
    from baseline.r1i import report_lme
    nb = C.setup_nebula(require_patched=True)
    store, y_test, ntr, pool, pool_n = dil_inputs.load_inputs(a.store, a.tokens, a.ranking, a.split_dir)
    tokens = a.tokens or C.find_dir_with("all.npz")
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    specs = D.set_list()
    S, n = len(specs), (a.limit_test or len(y_test))
    fam, seeds = a.family, a.seeds
    windowed = fam in ("r1", "r1d")
    models = {}
    for s in seeds:
        if windowed:
            m = pe.build_chunks(len(vocab), pe_mode="paper", pool_mode="attn")
            m.load_state_dict(torch.load(GA.find_file(fam, f"seed{s}.pt", a.search), map_location="cpu", weights_only=True))
            models[s] = m.to(a.device).eval()
        else:
            models[s] = GA.load_scorer(fam, s, a.search, a.device)
    res = {s: np.zeros((S, n), dtype=np.float32) for s in seeds}
    resmax = {s: np.zeros((S, n), dtype=np.float32) for s in seeds} if fam == "r1d" else {}
    tot = np.zeros((S, n), dtype=np.int64)
    nwin = np.zeros((S, n), dtype=np.int32)
    n_unique, n_all = 0, 0
    t0 = time.time()
    for c0 in range(0, n, a.chunk):
        c1 = min(c0 + a.chunk, n)
        built = [D.build_all(store, ntr, t, specs, pool, pool_n) for t in range(c0, c1)]
        for i in range(c1 - c0):
            for j, sp in enumerate(specs):
                tot[j, c0 + i] = built[i][sp["name"]][1]
        if windowed:
            keys, uniq, idx_list, counts = {}, [], [], []
            for j, sp in enumerate(specs):
                for i in range(c1 - c0):
                    tok, total, _ = built[i][sp["name"]]
                    w = windows_from(tok[:min(total, CUT)], total)
                    if len(w) != D.n_win(total):
                        stop(a.out, f"set {sp['name']} report {c0 + i}: {len(w)} windows, expected {D.n_win(total)}")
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
            starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
            for s in seeds:
                zu = score_windows(models[s], Wu, a.device, bs=2048)
                z = zu[allidx]
                rep = (report_lme(z, counts) if fam == "r1d" else report_max(z, counts)).reshape(S, c1 - c0)
                res[s][:, c0:c1] = rep
                if fam == "r1d":
                    resmax[s][:, c0:c1] = report_max(z, counts).reshape(S, c1 - c0)
        else:
            width = 512 if fam == "m3" else 4096
            keys, uniq, uniq_tot, idx = {}, [], [], np.zeros((S, c1 - c0), dtype=np.int64)
            for j, sp in enumerate(specs):
                for i in range(c1 - c0):
                    tok, total, _ = built[i][sp["name"]]
                    nch = int(min(max(-(-min(total, 4096) // 512), 1), 8)) if fam == "m4" else 0
                    b = tok[:width].tobytes() + bytes([nch])
                    u = keys.get(b)
                    if u is None:
                        u = keys[b] = len(uniq)
                        uniq.append(tok[:width].copy())
                        uniq_tot.append(total)
                    idx[j, i] = u
            Xu, Tu = np.stack(uniq), np.asarray(uniq_tot)
            n_unique += len(Xu)
            n_all += idx.size
            for s in seeds:
                zu = models[s](Xu, Tu)
                res[s][:, c0:c1] = zu[idx]
        print(f"[{fam}] reports {c1}/{n}: windows or arrays {n_all:,}, scored {n_unique:,} ({time.time() - t0:.0f}s)", flush=True)
    # ---- checks
    chk = {"family": fam, "n_reports": n, "scored_distinct": int(n_unique), "scored_total_before_sharing": int(n_all), "tolerance": TOL, "unedited_vs_stored_april_logits_max_abs_diff": {}, "unedited_auc": {}}
    from baseline import common as C2
    for s in seeds:
        ref = np.load(GA.find_file(fam, f"seed{s}_april.npy", a.search)).astype(np.float64).reshape(-1)[:n]
        d = float(np.abs(ref - res[s][0].astype(np.float64)).max())
        chk["unedited_vs_stored_april_logits_max_abs_diff"][f"seed{s}"] = d
        from sklearn.metrics import roc_auc_score
        auc = float(roc_auc_score(y_test[:n], res[s][0])) if n == len(y_test) else None
        chk["unedited_auc"][f"seed{s}"] = auc
    os.makedirs(a.out, exist_ok=True)
    json.dump(chk, open(os.path.join(a.out, f"checks_score_{fam}.json"), "w"), indent=1)
    worst = max(chk["unedited_vs_stored_april_logits_max_abs_diff"].values())
    if worst >= TOL:
        stop(a.out, f"{fam}: unedited scores differ from the stored April logits by {worst:.2e} (limit {TOL})")
    if n == len(y_test) and min(v for v in chk["unedited_auc"].values()) < AUC_MIN:
        stop(a.out, f"{fam}: a seed has unedited April AUC below {AUC_MIN}")
    names = np.array([sp["name"] for sp in specs])
    extra = {"nwin": nwin} if windowed else {}
    if fam == "r1d":
        extra.update({f"seedmax{s}": resmax[s] for s in seeds})
    np.savez_compressed(os.path.join(a.out, f"scores_{fam}.npz"), names=names, tot=tot, **extra, **{f"seed{s}": res[s] for s in seeds})
    print("done", fam, json.dumps({"max_diff_unedited": worst, "distinct_scored": int(n_unique)}), flush=True)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [f for f in a.families if not os.path.exists(os.path.join(a.out, f"scores_{f}.npz"))]
    running, t0 = {}, time.time()
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                f = jobs.pop(0)
                log = open(os.path.join(a.out, "logs", f"score_{f}.log"), "a")
                cmd = [sys.executable, "-m", "baseline.dil_score", "--family", f, "--search", a.search, "--out", a.out, "--device", a.device, "--chunk", str(a.chunk), "--seeds"] + [str(s) for s in a.seeds] + \
                      (["--limit-test", str(a.limit_test)] if a.limit_test else [])
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), f, log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started {f}", flush=True)
        for g, (p, f, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: {f} exited with {p.returncode}", flush=True)
                print("".join(open(log.name).readlines()[-3:])[-600:], flush=True)
                if p.returncode:
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"{f} failed")
                del running[g]
        time.sleep(10)
    print(f"all families finished in {(time.time() - t0) / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", default="r1d", choices=["r1d", "r1", "m3", "m4"])
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--families", nargs="*", default=["r1d", "r1", "m4", "m3"])
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=list(range(10)))
    ap.add_argument("--store", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--ranking", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--chunk", type=int, default=128)
    ap.add_argument("--limit-test", type=int, default=0, help="smoke test only: the first N April reports")
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
