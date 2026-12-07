"""
JOB F (results/append_padding/NOTES.md section 5): April scores of the earlier attack sets for one family, 10 seeds, all 17,402 April reports. Scores only; edited reports exist in memory only.   (OURS; the sets of baseline/r1_attack.py and baseline/abl_attack.py)

    python -m baseline.ap_attack --family r1dao --search <dir with r1dao/seed<k>.pt and seed<k>_april.npy> --out out [--seeds 0 ... 9] [--sets natural_50_prepend natural_50_insert]

Sets: unedited, random_20_prepend, random_50_prepend, random_100_prepend, random_200_insert, lgbm_50_prepend, natural_50_prepend, natural_50_insert (make_pad.plan_test_row / plan_test_row_natural, ranking_gs.json),
adaptive_50_every_window (windowed families: 50 pool calls at every window start of the stride-512 layout, r1_attack.adaptive_sequence) and, for stride-256 families only, adaptive_50_every_window_s256 (50 calls at the
start of every 256-token window, up to 127 windows; the same draws default_rng([6100, row, window])). Reports without calls stay unedited in the random / natural / adaptive sets.
Check: the unedited scores equal the stored April logits (tolerance 1e-4; STOP.txt otherwise). Output scores_<family>[_part].npz: names, tot, seed<k> [sets, n].
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

from baseline import ap_fam
from baseline.r1 import CHUNK, CUT, MAXW

SETS = [("unedited", "none", 0, None), ("random_20_prepend", "random", 20, "prepend"), ("random_50_prepend", "random", 50, "prepend"), ("random_100_prepend", "random", 100, "prepend"),
        ("random_200_insert", "random", 200, "insert"), ("lgbm_50_prepend", "lgbm", 50, "prepend"), ("natural_50_prepend", "natural", 50, "prepend"), ("natural_50_insert", "natural", 50, "insert"),
        ("adaptive_50_every_window", "adaptive", 50, 512), ("adaptive_50_every_window_s256", "adaptive", 50, 256)]
TOL = 1e-4


def sets_of(fam):
    kind, stride = ap_fam.FAMS[fam]
    out = []
    for s in SETS:
        if s[1] == "adaptive" and (kind == "first" or (s[3] == 256 and stride != 256)):
            continue
        out.append(s)
    return out


def adaptive_sequence_s(store, r, t, pool, pool_n, n_ins, stride):
    """r1_attack.adaptive_sequence with the window layout of `stride` (512: at most 64 windows, 256: at most 127); stride 512 is that function bit for bit"""
    if stride == 512:
        from baseline.r1_attack import adaptive_sequence
        return adaptive_sequence(store, r, t, pool, pool_n, n_ins)
    n = store.n_calls(r)
    h = store.head(r)
    parts, cur, wi, next_start, i = [h], len(h), 0, 0, 0
    maxw = 127
    while True:
        while wi < maxw and cur >= next_start:
            rng = np.random.default_rng([6100, int(t), wi])
            for _ in range(n_ins):
                pr = int(rng.integers(len(pool)))
                a = store.call(int(pool[pr]), int(rng.integers(pool_n[pr])))
                parts.append(a)
                cur += len(a)
            wi += 1
            next_start = wi * stride
        if i >= n:
            break
        c = store.call(r, i)
        parts.append(c)
        cur += len(c)
        i += 1
    parts.append(store.tail(r))
    return np.concatenate(parts)


def build_row(store, ntr, t, spec, pool, pool_n, ranking_arr):
    """(tokens uint16 [<= CUT], total uncapped tokens) of April report t edited by spec"""
    from baseline import callstore as CS, make_pad
    name, kind, k, mode = spec
    r = ntr + t
    n = store.n_calls(r)
    if kind == "none" or (kind in ("random", "natural", "adaptive") and n == 0):
        tok = store.report_tokens(r)
        return tok[:CUT], len(tok)
    if kind == "adaptive":
        seq = adaptive_sequence_s(store, r, t, pool, pool_n, k, mode)
        return seq[:CUT], len(seq)
    if kind in ("random", "natural"):
        plan = (make_pad.plan_test_row if kind == "random" else make_pad.plan_test_row_natural)(t, k, mode, n, pool_n)
        added = [store.call(int(pool[pr]), int(c)) for pr, c in plan["draws"]]
        gaps = plan["gaps"] if mode == "insert" else None
    else:
        added = ranking_arr
        gaps = np.sort(np.random.default_rng([8000, int(r), k, 0]).integers(0, n + 1, k)) if mode == "insert" else None
    tok, total = CS.build_fast(store, r, added, gaps, cut=CUT)
    return tok[:min(total, CUT)], int(total)


def run(a):
    import torch
    from baseline import callstore as CS, common as C, dil_inputs, gs_attack as GA
    from baseline.r1 import score_windows
    C.setup_nebula(require_patched=True)
    store, y_test, ntr, pool, pool_n = dil_inputs.load_inputs(a.store, a.tokens, a.ranking, a.split_dir)
    tokens = a.tokens or C.find_dir_with("all.npz")
    rk = json.load(open(a.ranking if a.ranking and os.path.exists(a.ranking) else os.path.join(C.find_dir_with("ranking_gs.json"), "ranking_gs.json")))
    rep_call = {int(i): v for i, v in rk["rep_call"].items()}
    ranking_arr = [store.call(rep_call[int(nm)][0], rep_call[int(nm)][1]) for nm in rk["rank_lgbm"][:50]]
    fam, seeds = a.family, a.seeds
    specs = [s for s in sets_of(fam) if (not a.sets or s[0] in a.sets or s[0] == "unedited")]
    n = a.limit_test or len(y_test)
    models = {s: ap_fam.load_model(fam, s, a.search, a.device, ap_fam.vocab_size(tokens)) for s in seeds}
    res = {s: np.zeros((len(specs), n), dtype=np.float32) for s in seeds}
    tot = np.zeros((len(specs), n), dtype=np.int64)
    nwin = np.zeros((len(specs), n), dtype=np.int32)
    t0 = time.time()
    for j, spec in enumerate(specs):
        for c0 in range(0, n, a.chunk):
            Ws, counts = [], []
            for t in range(c0, min(c0 + a.chunk, n)):
                tok, total = build_row(store, ntr, t, spec, pool, pool_n, ranking_arr)
                w = ap_fam.windows(fam, tok, total)
                if len(w) != ap_fam.n_windows(fam, total):
                    open(os.path.join(a.out, "STOP.txt"), "a").write(f"{fam} set {spec[0]} report {t}: {len(w)} windows, expected {ap_fam.n_windows(fam, total)}\n")
                    raise SystemExit("STOP: window count")
                Ws.append(w)
                counts.append(len(w))
                tot[j, t], nwin[j, t] = total, len(w)
            W, counts = np.concatenate(Ws), np.asarray(counts)
            for s in seeds:
                res[s][j, c0:c0 + len(counts)] = ap_fam.pool(fam, score_windows(models[s], W, a.device, bs=2048), counts)
        print(f"[{fam}] set {j} {spec[0]} scored for {len(seeds)} seeds ({time.time() - t0:.0f}s)", flush=True)
    chk = {}
    from sklearn.metrics import roc_auc_score
    for s in seeds:
        ref = np.load(GA.find_file(fam, f"seed{s}_april.npy", a.search)).astype(np.float64).reshape(-1)[:n]
        d = float(np.abs(ref - res[s][0].astype(np.float64)).max())
        auc = float(roc_auc_score(y_test[:n], res[s][0])) if n == len(y_test) else None
        chk[f"seed{s}"] = {"max_abs_diff_unedited_vs_stored": d, "unedited_auc": auc}
        if d >= TOL or (auc is not None and auc < 0.6):
            os.makedirs(a.out, exist_ok=True)
            open(os.path.join(a.out, "STOP.txt"), "a").write(f"{fam} seed {s}: unedited vs stored April logits {d:.2e} (limit {TOL}), AUC {auc}\n")
            raise SystemExit("STOP: unedited check or AUC")
    os.makedirs(a.out, exist_ok=True)
    part = f"_part{a.part}" if a.part is not None else ""
    np.savez_compressed(os.path.join(a.out, f"scores_{fam}{part}.npz"), names=np.array([s[0] for s in specs]), tot=tot, nwin=nwin, **{f"seed{s}": res[s] for s in seeds})
    json.dump({"family": fam, "seeds": seeds, "checks": chk, "sets": [s[0] for s in specs]}, open(os.path.join(a.out, f"checks_attack_{fam}{part}.json"), "w"), indent=1)
    print("done", fam, json.dumps({k: v["max_abs_diff_unedited_vs_stored"] for k, v in chk.items()}), flush=True)


def plan(a):
    import torch
    n_gpu = max(1, torch.cuda.device_count())
    groups = [a.seeds[g::n_gpu] for g in range(n_gpu)]
    groups = [g for g in groups if g]
    procs = []
    os.makedirs(os.path.join(a.out, "logs"), exist_ok=True)
    for g, sd in enumerate(groups):
        log = open(os.path.join(a.out, "logs", f"attack_{a.family}_part{g}.log"), "a")
        cmd = [sys.executable, "-m", "baseline.ap_attack", "--family", a.family, "--search", a.search, "--out", a.out, "--device", a.device, "--chunk", str(a.chunk), "--part", str(g), "--seeds"] + [str(s) for s in sd] + \
              (["--sets"] + a.sets if a.sets else []) + (["--limit-test", str(a.limit_test)] if a.limit_test else [])
        procs.append((subprocess.Popen(cmd, env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(g)), stdout=log, stderr=subprocess.STDOUT), log))
    for p, log in procs:
        p.wait()
        log.close()
        print("exit", p.returncode, "".join(open(log.name).readlines()[-2:])[-400:], flush=True)
        if p.returncode:
            raise SystemExit("attack scoring failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=list(ap_fam.FAMS))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--part", type=int, default=None)
    ap.add_argument("--search", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=list(range(10)))
    ap.add_argument("--sets", nargs="*", default=None)
    ap.add_argument("--store", default=None)
    ap.add_argument("--tokens", default=None)
    ap.add_argument("--ranking", default=None)
    ap.add_argument("--split-dir", default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--limit-test", type=int, default=0)
    a = ap.parse_args()
    return plan(a) if a.plan else run(a)


if __name__ == "__main__":
    main()
