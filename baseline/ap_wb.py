"""
JOB F (results/append_padding/NOTES.md section 5): white-box PREPEND greedy attack (the greedy of baseline/twolevel_attack.py: 500 April malware reports, 200 candidate calls per step, 50 steps, padded-benign scoring as Stage J) on a family
of this job (m3a: the first window; r1da / r1dao: all windows, stride 512 / 256, log-mean-exp), one seed per process.   (OURS; baseline/r1_wb.py with strides)

    python -m baseline.ap_wb --family r1dao --seed 0 --search <dir with r1dao/seed0.pt ...> --out out [--plan --seeds 0 1 2]
Check: the unedited scores equal the stored April logits (tolerance 1e-4). Output wb_<family>_seed<k>.npz (the Stage J format).
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np

from baseline import ap_fam
from baseline.r1 import CUT


def run(a):
    import torch
    from baseline import common as C, gs_attack as GA
    from baseline import twolevel_attack as TA
    from baseline.r1 import score_windows
    C.setup_nebula(require_patched=True)
    store, y_test, ntr, ranking, pool, pool_n = GA.inputs(argparse.Namespace(store=a.store, tokens=a.tokens, ranking=a.ranking, split_dir=a.split_dir))
    tokens = a.tokens or C.find_dir_with("all.npz")
    fam = a.family
    m = ap_fam.load_model(fam, a.seed, a.search, a.device, ap_fam.vocab_size(tokens))
    kind = ap_fam.FAMS[fam][0]
    cut = 512 if kind == "first" else CUT

    def scorer(tok, tot):
        Ws, counts = [], []
        for i in range(len(tok)):
            w = ap_fam.windows(fam, tok[i], int(tot[i]))
            Ws.append(w)
            counts.append(len(w))
        return ap_fam.pool(fam, score_windows(m, np.concatenate(Ws), a.device, bs=2048), np.asarray(counts))

    def check(z0):
        ref = np.load(GA.find_file(fam, f"seed{a.seed}_april.npy", a.search)).astype(np.float64).reshape(-1)[:len(z0)]
        d = float(np.abs(ref - np.asarray(z0, dtype=np.float64)).max())
        if d >= 1e-4:
            os.makedirs(a.out, exist_ok=True)
            open(os.path.join(a.out, "STOP.txt"), "a").write(f"{fam} seed {a.seed}: unedited scores differ from the stored April logits by {d:.2e}\n")
            raise SystemExit("STOP: unedited check failed")
        print(f"[{fam} seed {a.seed}] unedited scores = stored April logits (max difference {d:.2e})", flush=True)
    if a.limit_test:
        y_test = y_test[:a.limit_test]
    out = TA.greedy(store, ntr, y_test, pool, scorer, cut, n_wb=a.n_wb, steps=a.steps, group=a.group, label=f"{fam} seed {a.seed}", log=lambda s: print(s, flush=True), check=check)
    os.makedirs(a.out, exist_ok=True)
    np.savez_compressed(os.path.join(a.out, f"wb_{fam}_seed{a.seed}.npz"), **out)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    jobs = [s for s in a.seeds if not os.path.exists(os.path.join(a.out, f"wb_{a.family}_seed{s}.npz"))]
    running = {}
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    t0 = time.time()
    while jobs or running:
        for g in range(n_gpu):
            if g not in running and jobs:
                s = jobs.pop(0)
                log = open(os.path.join(a.out, "logs", f"wb_{a.family}_seed{s}.log"), "a")
                cmd = [sys.executable, "-m", "baseline.ap_wb", "--family", a.family, "--seed", str(s), "--search", a.search, "--out", a.out, "--device", a.device, "--steps", str(a.steps), "--n-wb", str(a.n_wb), "--group", str(a.group)]
                running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), s, log)
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started white-box seed {s}", flush=True)
        for g, (p, s, log) in list(running.items()):
            if p.poll() is not None:
                log.close()
                print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: seed {s} exited with {p.returncode}", flush=True)
                if p.returncode:
                    for q, _, _ in running.values():
                        if q.poll() is None:
                            q.terminate()
                    raise SystemExit(f"white-box seed {s} failed: " + "".join(open(log.name).readlines()[-3:])[-500:])
                del running[g]
        time.sleep(10)


def main():
    from baseline import twolevel_attack as TA
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=list(ap_fam.FAMS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--store", default="all.npz")
    ap.add_argument("--ranking", default="ranking_gs.json")
    ap.add_argument("--split-dir", default="split")
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--steps", type=int, default=TA.WB_STEPS)
    ap.add_argument("--n-wb", type=int, default=TA.N_WB)
    ap.add_argument("--group", type=int, default=8)
    ap.add_argument("--limit-test", type=int, default=0, help="smoke test only: the first N April reports")
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
