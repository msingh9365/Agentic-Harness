"""
M3-T (results/timeline_model/NOTES.md section 6), white-box greedy attack on a 512-token model (one seed per process): the greedy attack of baseline/twolevel_attack.py (500 April malware reports = the `sel` of Stage J, 200 candidate
calls per step, prepend, 50 steps; padded-benign scoring as Stage J) with the scorer of the FIRST 512 TOKENS of the edited report (the same code path for M3 on R0 and for T1 / T2 on their stores).   (OURS; the structure of baseline/r1_wb.py)

    python -m baseline.tm_wb --family t1 --plan --seeds 0 1 2 --search <dir with <family>/seed<k>.pt and seed<k>_april.npy> --out out
Check: the unedited scores equal the stored April logits (tolerance 2e-3). Output wb_<family>_seed<k>.npz (the format of Stage J). The weights folder name is the family (m3, t1, t2); the call store is the one of the attached representation.
"""
import argparse
import json
import os

import numpy as np

from baseline import callstore as CS, common as C, gs_attack as GA, pe
from baseline import twolevel_attack as TA


def main():
    import torch
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--family", default="m3", choices=["m3", "t1", "t2"], help="weights folder")
    ap.add_argument("--plan", action="store_true", help="run --seeds on the available GPUs, one process per GPU")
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
    ap.add_argument("--group", type=int, default=40)
    a = ap.parse_args()
    if a.plan:
        import subprocess
        import sys
        import time
        n_gpu = max(1, torch.cuda.device_count())
        jobs = [s for s in a.seeds if not os.path.exists(os.path.join(a.out, f"wb_{a.family}_seed{s}.npz"))]
        running, t0 = {}, time.time()
        os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
        while jobs or running:
            for g in range(n_gpu):
                if g not in running and jobs:
                    s_ = jobs.pop(0)
                    log = open(os.path.join(a.out, "logs", f"wb_{a.family}_seed{s_}.log"), "a")
                    cmd = [sys.executable, "-m", "baseline.r1_wb", "--seed", str(s_), "--family", a.family, "--search", a.search, "--out", a.out, "--store", a.store, "--ranking", a.ranking, "--split-dir", a.split_dir, "--device", a.device, "--steps", str(a.steps), "--n-wb", str(a.n_wb), "--group", str(a.group)]
                    running[g] = (subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), s_, log)
                    print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: started white-box seed {s_}", flush=True)
            for g, (p_, s_, log) in list(running.items()):
                if p_.poll() is not None:
                    log.close()
                    print(f"[{(time.time() - t0) / 60:.1f} min] GPU {g}: seed {s_} exited with {p_.returncode}", flush=True)
                    print("".join(open(log.name).readlines()[-3:])[-500:], flush=True)
                    if p_.returncode:
                        for q, _, _ in running.values():
                            if q.poll() is None:
                                q.terminate()
                        raise SystemExit(f"white-box seed {s_} failed")
                    del running[g]
            time.sleep(10)
        return
    C.setup_nebula(require_patched=True)
    store, y_test, ntr, ranking, pool, pool_n = GA.inputs(a)
    tokens = a.tokens or C.find_dir_with("all.npz")
    vocab = json.load(open(os.path.join(tokens, "variants", "bpe50k_fix", "vocab.json")))
    GA.find_file(a.family, f"seed{a.seed}.pt", a.search)
    m = pe.build_chunks(len(vocab), pe_mode="paper", pool_mode="attn")
    m.load_state_dict(torch.load(GA.find_file(a.family, f"seed{a.seed}.pt", a.search), map_location="cpu", weights_only=True))
    m = m.to(a.device).eval()

    CUT = 512

    def scorer(tok, tot):
        z = np.zeros(len(tok), dtype=np.float32)
        with torch.no_grad():
            for i in range(0, len(tok), 2048):
                x = torch.from_numpy(np.asarray(tok[i:i + 2048]).astype(np.int64)).to(a.device)
                z[i:i + 2048] = m(x).float().cpu().numpy().reshape(-1)
        return z
    out = TA.greedy(store, ntr, y_test, pool, scorer, CUT, n_wb=a.n_wb, steps=a.steps, group=a.group, label=f"{a.family} seed {a.seed}", log=lambda s: print(s, flush=True),
                    check=lambda z0: GA.check_unedited(a.family, a.seed, z0, a.search, log=lambda mm: print(mm, flush=True)))
    os.makedirs(a.out, exist_ok=True)
    np.savez_compressed(os.path.join(a.out, f"wb_{a.family}_seed{a.seed}.npz"), **out)


if __name__ == "__main__":
    main()
